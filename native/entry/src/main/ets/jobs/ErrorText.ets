import { BusinessError } from '@kit.BasicServicesKit';
import { I18n } from '../data/I18n';

interface UserFacingFailure {
  userMessage?: string;
}

/**
 * Formats any caught value (`Error`, HarmonyOS `BusinessError`, string, or unknown)
 * into clean human-readable text without leaking `[object Object]`.
 *
 * Priority:
 *  1. `userMessage` (custom friendly message)
 *  2. HarmonyOS `BusinessError` (`message (error code N)` or `Error code N`)
 *  3. Standard `Error` (`error.message`)
 *  4. Non-empty string / fallback text
 */
export function errorText(error: Object | null | undefined): string {
  if (error === undefined || error === null) {
    return I18n.t('未知错误');
  }
  if (typeof error === 'string') {
    const trimmed = error.trim();
    return trimmed.length > 0 ? trimmed : I18n.t('未知错误');
  }
  const friendly = (error as UserFacingFailure).userMessage;
  if (typeof friendly === 'string' && friendly.trim().length > 0) {
    return friendly.trim();
  }
  const business = error as BusinessError;
  if (typeof business.code === 'number') {
    const detail = typeof business.message === 'string' ? business.message.trim() : '';
    return detail.length > 0
      ? detail + I18n.t('（错误码 ') + String(business.code) + I18n.t('）')
      : I18n.t('错误码 ') + String(business.code);
  }
  if (error instanceof Error) {
    const msg = (error.message || '').trim();
    return msg.length > 0 ? msg : I18n.t('未知错误');
  }
  const text = String(error).trim();
  if (text.length === 0 || text === '[object Object]') {
    return I18n.t('未知错误');
  }
  return text;
}
