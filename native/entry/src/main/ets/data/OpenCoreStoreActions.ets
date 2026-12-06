import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { QmartAppSummary, QmartExploreCard } from './QmartApi';

export class OpenCoreStoreActions {
  static preferredOfficialStoreUrl(app?: QmartAppSummary): string {
    if (!app) {
      return '';
    }
    const ag = (app.appgallery_url ?? '').trim();
    if (ag.startsWith('https://') || ag.startsWith('http://')) {
      return ag;
    }
    const at = (app.apptest_url ?? '').trim();
    if (at.startsWith('https://') || at.startsWith('http://')) {
      return at;
    }
    return '';
  }

  static hasOfficialStoreChannel(app?: QmartAppSummary): boolean {
    return OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0;
  }

  static isExploreCardEligible(card?: QmartExploreCard): boolean {
    if (!card || !card.apps || card.apps.length === 0) {
      return false;
    }
    if (card.card_type === 'two_column_pair' && card.apps.length < 2) {
      return false;
    }
    if (card.app_ids && card.app_ids.length > card.apps.length) {
      return false;
    }
    for (let i = 0; i < card.apps.length; i++) {
      if (!OpenCoreStoreActions.hasOfficialStoreChannel(card.apps[i])) {
        return false;
      }
    }
    return true;
  }

  static filterEligibleExploreCards(cards?: QmartExploreCard[]): QmartExploreCard[] {
    const out: QmartExploreCard[] = [];
    if (!cards) {
      return out;
    }
    for (let i = 0; i < cards.length; i++) {
      if (OpenCoreStoreActions.isExploreCardEligible(cards[i])) {
        out.push(cards[i]);
      }
    }
    return out;
  }

  static hasAppGallery(app?: QmartAppSummary): boolean {
    const ag = (app?.appgallery_url ?? '').trim();
    return ag.startsWith('https://') || ag.startsWith('http://');
  }

  static hasAppTest(app?: QmartAppSummary): boolean {
    const at = (app?.apptest_url ?? '').trim();
    return at.startsWith('https://') || at.startsWith('http://');
  }

  static pillLabel(app?: QmartAppSummary, locale: string = 'zh-Hans'): string {
    const isZh = (locale || 'zh-Hans').toLowerCase().startsWith('zh');
    if (OpenCoreStoreActions.hasAppGallery(app)) {
      return 'AppGallery';
    }
    if (OpenCoreStoreActions.hasAppTest(app)) {
      return isZh ? '邀测' : 'AppTest';
    }
    return isZh ? '查看' : 'View';
  }

  static async openOfficialStoreUrl(
    context: common.UIAbilityContext,
    rawUrl: string,
    locale: string = 'zh-Hans'
  ): Promise<boolean> {
    const url = (rawUrl || '').trim();
    const isZh = (locale || 'zh-Hans').toLowerCase().startsWith('zh');
    if (!url.startsWith('https://') && !url.startsWith('http://')) {
      promptAction.showToast({
        message: isZh ? '当前区域暂无官方 AppGallery / AppTest 链接' : 'No official AppGallery / AppTest link for your region'
      });
      return false;
    }
    try {
      await context.startAbility({
        action: 'ohos.want.action.viewData',
        uri: url
      });
      return true;
    } catch (err) {
      promptAction.showToast({
        message: isZh
          ? `无法打开官方渠道：${String(err)}`
          : `Unable to open official store: ${String(err)}`
      });
      return false;
    }
  }

  static async openAppOfficialChannel(
    context: common.UIAbilityContext,
    app: QmartAppSummary | undefined,
    locale: string = 'zh-Hans'
  ): Promise<boolean> {
    const url = OpenCoreStoreActions.preferredOfficialStoreUrl(app);
    if (url.length === 0) {
      return false;
    }
    return OpenCoreStoreActions.openOfficialStoreUrl(context, url, locale);
  }
}
