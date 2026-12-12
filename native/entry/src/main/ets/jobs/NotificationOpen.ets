/**
 * Qmart Open Core — Deep Link & Notification Intent Router.
 *
 * Parses incoming `qmart-opencore://`, `qmart://`, and configured catalog web URLs
 * (`https://<active-host>/apps/...`, `/explore/...`) into structured navigation targets
 * while explicitly blocking legacy `install/` schemes in Open Core builds. Queues
 * targets until `UIContext` and the page router are ready, then routes via `StorePageMotion`.
 */
import { Want } from '@kit.AbilityKit';
import { router, UIContext } from '@kit.ArkUI';
import { QmartApi } from '../data/QmartApi';
import { StorePageMotion } from '../theme/StorePageMotion';

export class NotificationTarget {
  kind: 'detail' | 'story' | 'upload' | 'updates' | 'settings' | 'home' = 'home';
  slug: string = '';
  cardId: number = 0;

  static parse(uri: string): NotificationTarget | undefined {
    const clean = (uri ?? '').trim();
    if (clean.length === 0 || clean.length > 512) {
      return undefined;
    }

    // Explicitly reject any install/ scheme paths in Open Core
    if (/^qmart(?:-opencore)?:\/\/install(?:[/?#].*)?$/i.test(clean)) {
      return undefined;
    }

    const deepApp = /^qmart(?:-opencore)?:\/\/(?:app|apps)\/([^/?#]+)/i.exec(clean);
    if (deepApp && deepApp[1]) {
      const target = new NotificationTarget();
      target.kind = 'detail';
      try {
        target.slug = decodeURIComponent(deepApp[1]).trim();
      } catch (_) {
        target.slug = deepApp[1].trim();
      }
      return target.slug.length > 0 ? target : undefined;
    }

    const deepStory = /^qmart(?:-opencore)?:\/\/story\/(-?\d+)(?:[/?#].*)?$/i.exec(clean);
    if (deepStory && deepStory[1]) {
      const parsedId = parseInt(deepStory[1], 10);
      if (Number.isFinite(parsedId)) {
        const target = new NotificationTarget();
        target.kind = 'story';
        target.cardId = parsedId;
        return target;
      }
      return undefined;
    }

    if (/^qmart(?:-opencore)?:\/\/upload(?:[/?#].*)?$/i.test(clean)) {
      const target = new NotificationTarget();
      target.kind = 'upload';
      return target;
    }

    if (/^qmart(?:-opencore)?:\/\/updates(?:[/?#].*)?$/i.test(clean)) {
      const target = new NotificationTarget();
      target.kind = 'updates';
      return target;
    }

    if (/^qmart(?:-opencore)?:\/\/settings(?:[/?#].*)?$/i.test(clean)) {
      const target = new NotificationTarget();
      target.kind = 'settings';
      return target;
    }

    if (/^qmart(?:-opencore)?:\/\/(?:home|store)?(?:[/?#].*)?$/i.test(clean)) {
      const target = new NotificationTarget();
      target.kind = 'home';
      return target;
    }

    // Minimal deep links: `qmart-opencore:{slug}`, `qmart-opencore://{slug}`, `qmart:{slug}`
    const minimalApp = /^qmart(?:-opencore)?:\/*([^/?#:]+)(?:[?#].*)?$/i.exec(clean);
    if (minimalApp && minimalApp[1]) {
      let slugVal = minimalApp[1].trim();
      try {
        slugVal = decodeURIComponent(slugVal).trim();
      } catch (_) {
        // keep raw slug
      }
      const lowerSlug = slugVal.toLowerCase();
      if (
        slugVal.length > 0 &&
        lowerSlug !== 'install' &&
        lowerSlug !== 'home' &&
        lowerSlug !== 'store' &&
        lowerSlug !== 'upload' &&
        lowerSlug !== 'updates' &&
        lowerSlug !== 'settings' &&
        lowerSlug !== 'app' &&
        lowerSlug !== 'apps' &&
        lowerSlug !== 'story'
      ) {
        const target = new NotificationTarget();
        target.kind = 'detail';
        target.slug = slugVal;
        return target;
      }
    }

    const configuredBase = QmartApi.getBaseUrl().replace(/\/+$/, '').toLowerCase();
    const lowClean = clean.toLowerCase();
    let webPath = '';
    if (lowClean.startsWith(`${configuredBase}/`)) {
      webPath = clean.substring(configuredBase.length);
    } else if (lowClean.startsWith('https://mart.qabc.net/')) {
      webPath = clean.substring('https://mart.qabc.net'.length);
    }

    if (webPath.length > 0) {
      const webApp = /^\/apps\/([^/?#]+)/i.exec(webPath);
      if (webApp && webApp[1]) {
        const target = new NotificationTarget();
        target.kind = 'detail';
        try {
          target.slug = decodeURIComponent(webApp[1]).trim();
        } catch (_) {
          target.slug = webApp[1].trim();
        }
        return target.slug.length > 0 ? target : undefined;
      }

      const webStory = /^\/explore\/(-?\d+)(?:[/?#].*)?$/i.exec(webPath);
      if (webStory && webStory[1]) {
        const parsedId = parseInt(webStory[1], 10);
        if (Number.isFinite(parsedId)) {
          const target = new NotificationTarget();
          target.kind = 'story';
          target.cardId = parsedId;
          return target;
        }
      }
    }

    return undefined;
  }
}

export class NotificationOpen {
  private static pending: NotificationTarget | undefined;
  private static ui: UIContext | undefined;
  private static timer: number = -1;
  private static attempts: number = 0;
  private static routing: boolean = false;

  static receive(want: Want): boolean {
    let uri = String(want.uri ?? '').trim();
    if (uri.length === 0 && want.parameters) {
      const params = want.parameters as Record<string, Object>;
      const candidate = params['targetUrl'] ?? params['url'] ?? params['deep_link'] ?? params['target_url'] ?? '';
      uri = String(candidate ?? '').trim();
    }
    const target = NotificationTarget.parse(uri);
    if (!target) {
      return false;
    }
    NotificationOpen.pending = target;
    NotificationOpen.attempts = 0;
    return true;
  }

  static configure(ui: UIContext): void {
    NotificationOpen.ui = ui;
  }

  static openPending(): void {
    if (!NotificationOpen.pending || !NotificationOpen.ui || NotificationOpen.routing || NotificationOpen.timer !== -1) {
      return;
    }
    const state = NotificationOpen.ui.getRouter().getState();
    if (!state.path && !state.name) {
      if (++NotificationOpen.attempts <= 40) {
        NotificationOpen.timer = setTimeout(() => {
          NotificationOpen.timer = -1;
          NotificationOpen.openPending();
        }, 40);
      }
      return;
    }

    const target = NotificationOpen.pending;
    NotificationOpen.pending = undefined;
    const ui = NotificationOpen.ui;

    if (target.kind === 'detail' && target.slug.length > 0) {
      NotificationOpen.routing = true;
      StorePageMotion.pushUrl(
        { url: 'pages/QmartDetail', params: { slug: target.slug } },
        router.RouterMode.Standard,
        ui
      )
        .then(() => {
          NotificationOpen.routing = false;
          NotificationOpen.openPending();
        })
        .catch(() => {
          NotificationOpen.routing = false;
          if (!NotificationOpen.pending) {
            NotificationOpen.pending = target;
          }
        });
      return;
    }

    if (target.kind === 'story' && Number.isFinite(target.cardId)) {
      NotificationOpen.routing = true;
      StorePageMotion.pushUrl(
        { url: 'pages/QmartStoryDetail', params: { cardId: target.cardId } },
        router.RouterMode.Standard,
        ui
      )
        .then(() => {
          NotificationOpen.routing = false;
          NotificationOpen.openPending();
        })
        .catch(() => {
          NotificationOpen.routing = false;
          if (!NotificationOpen.pending) {
            NotificationOpen.pending = target;
          }
        });
      return;
    }

    if (target.kind === 'upload' || target.kind === 'updates') {
      AppStorage.setOrCreate<number>('qmartSwitchTab', target.kind === 'upload' ? 2 : 3);
      if (state.path !== 'pages/QmartHome' && state.name !== 'QmartHome') {
        NotificationOpen.routing = true;
        StorePageMotion.pushUrl(
          { url: 'pages/QmartHome' },
          router.RouterMode.Single,
          ui
        )
          .then(() => {
            NotificationOpen.routing = false;
            NotificationOpen.openPending();
          })
          .catch(() => {
            NotificationOpen.routing = false;
          });
      }
      return;
    }

    if (target.kind === 'settings') {
      NotificationOpen.routing = true;
      StorePageMotion.pushUrl(
        { url: 'pages/Settings' },
        router.RouterMode.Single,
        ui
      )
        .then(() => {
          NotificationOpen.routing = false;
          NotificationOpen.openPending();
        })
        .catch(() => {
          NotificationOpen.routing = false;
        });
      return;
    }

    if (state.path !== 'pages/QmartHome' && state.name !== 'QmartHome') {
      NotificationOpen.routing = true;
      StorePageMotion.pushUrl(
        { url: 'pages/QmartHome' },
        router.RouterMode.Single,
        ui
      )
        .then(() => {
          NotificationOpen.routing = false;
          NotificationOpen.openPending();
        })
        .catch(() => {
          NotificationOpen.routing = false;
        });
    }
  }

  static suspendRouting(): void {
    if (NotificationOpen.timer !== -1) {
      clearTimeout(NotificationOpen.timer);
    }
    NotificationOpen.timer = -1;
    NotificationOpen.ui = undefined;
  }
}
