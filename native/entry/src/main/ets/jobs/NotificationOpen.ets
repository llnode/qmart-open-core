import { Want } from '@kit.AbilityKit';
import { router, UIContext } from '@kit.ArkUI';
import { StorePageMotion } from '../theme/StorePageMotion';

export class NotificationTarget {
  kind: 'detail' | 'settings' | 'home' = 'home';
  slug: string = '';

  static parse(uri: string): NotificationTarget | undefined {
    const clean = (uri ?? '').trim();
    if (clean.length === 0 || clean.length > 512) {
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

    const webApp = /^https?:\/\/mart\.qabc\.net\/apps\/([^/?#]+)/i.exec(clean);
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
    const uri = String(want.uri ?? '');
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
