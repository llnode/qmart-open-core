import { common } from '@kit.AbilityKit';
import { pasteboard } from '@kit.BasicServicesKit';
import { promptAction } from '@kit.ArkUI';
import { AppMediaManagerPanel } from '../components/AppMediaManagerPanel';
import { AppGalleryPillButton, QmartAppIcon } from '../components/ExploreComponents';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { PlatinumVerifiedBadge, TriadAppShelf } from '../components/StoreShelves';
import { isQmartWideUi } from '../data/DisplayLayoutPolicy';
import { I18n } from '../data/I18n';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import {
  formatQmartBytes,
  formatQmartDateTime,
  formatQmartMinApi,
  QmartApi,
  QmartAppDetail,
  QmartAppRelatedData,
  QmartAppSummary,
  QmartClaimItem,
  QmartClaimStatus,
  QmartExploreCard,
  QmartGoogleLoginStart,
  QmartMediaItem,
  QmartPermissionItem,
  QmartReleaseItem,
  QmartReviewItem,
  QmartReviewsSummary,
  truncateQmartDescription
} from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { QmartUpdateService } from '../data/QmartUpdateService';

const DETAIL_HINT_PROBE_TTL_MS: number = 60 * 1000;
const GLOBAL_DETAIL_HINT_COOLDOWN_MS: number = 3 * 1000;
const recentDetailHintProbeAt: Map<string, number> = new Map<string, number>();
let lastGlobalDetailHintProbeAt: number = 0;

interface DetailRouteParams {
  slug?: string;
}

function safeThemeHex(raw?: string, fallback: string = '#0A59F7'): string {
  const c = (raw ?? '').trim();
  if (/^#[0-9a-fA-F]{6}$/.test(c) && c.toLowerCase() !== '#ffffff') {
    return c;
  }
  return fallback;
}

function readableButtonHex(hex6: string): string {
  const clean = hex6.replace('#', '');
  if (clean.length !== 6) {
    return '#0A59F7';
  }
  const r = parseInt(clean.substring(0, 2), 16);
  const g = parseInt(clean.substring(2, 4), 16);
  const b = parseInt(clean.substring(4, 6), 16);
  const luma = 0.299 * r + 0.587 * g + 0.114 * b;
  // Darken overly light theme colors (e.g. beige/cream hero covers) so white CTA labels remain legible
  if (luma > 148) {
    const scale = 122 / luma;
    const nr = Math.max(0, Math.min(255, Math.round(r * scale)));
    const ng = Math.max(0, Math.min(255, Math.round(g * scale)));
    const nb = Math.max(0, Math.min(255, Math.round(b * scale)));
    const toHex = (v: number): string => v.toString(16).padStart(2, '0');
    return `#${toHex(nr)}${toHex(ng)}${toHex(nb)}`;
  }
  return `#${clean}`;
}

function withAlphaHex(hex6: string, alphaHex: string): string {
  const clean = hex6.replace('#', '');
  if (clean.length === 6) {
    return `#${alphaHex}${clean}`;
  }
  return `#${alphaHex}0A59F7`;
}

@Entry
@Component
struct QmartDetail {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('qmartForegroundTick') @Watch('onAppForeground') foregroundTick: number = 0;
  @StorageProp('qmartForeground') @Watch('onForegroundStateChanged') appForeground: boolean = true;

  @State app: QmartAppDetail | undefined = undefined;
  @State reviewsSummary: QmartReviewsSummary | undefined = undefined;
  @State related: QmartAppRelatedData | undefined = undefined;
  @State loading: boolean = true;
  @State refreshingDetail: boolean = false;
  @State checkingUpdate: boolean = false;
  @State errorText: string = '';
  @State deviceTab: string = 'phone';
  @State introExpanded: boolean = false;
  @State showAllReleases: boolean = false;
  @State scrolledPastHeader: boolean = false;
  @State viewportHeight: number = 820;
  @State previewImages: string[] = [];
  @State previewIndex: number = 0;
  private previewSwiperController: SwiperController = new SwiperController();
  @State pageVisible: boolean = true;

  // Claim Modal State
  @State showClaimModal: boolean = false;
  @State claimStatus: QmartClaimStatus | undefined = undefined;
  @State claimMethod: string = 'github_file';
  @State activeClaim: QmartClaimItem | undefined = undefined;
  @State claimProofDetail: string = '';
  @State claimBusy: boolean = false;
  @State claimMessage: string = '';

  // Review Modal State
  @State showReviewModal: boolean = false;
  @State reviewStars: number = 5;
  @State reviewTitle: string = '';
  @State reviewContent: string = '';
  @State reviewBusy: boolean = false;
  @State reviewMessage: string = '';

  // Store Links Editor Modal State (AppGallery / AppTest URLs for developers/admins)
  @State showStoreLinksModal: boolean = false;
  @State editAppGalleryUrl: string = '';
  @State editAppTestUrl: string = '';
  @State storeLinksBusy: boolean = false;
  @State storeLinksMessage: string = '';

  // Native Media Manager Modal State (Screenshots + Icon + Hero Cover for volunteers/admins/owners)
  @State showMediaModal: boolean = false;

  // Shared inline developer login (Google + Email/Create Account)
  @State loginMode: string = 'login';
  @State loginEmail: string = '';
  @State loginUsername: string = '';
  @State loginDisplayName: string = '';
  @State loginPassword: string = '';
  @State loginBusy: boolean = false;
  @State hasDevToken: boolean = false;
  @State googleTx: QmartGoogleLoginStart | undefined = undefined;
  private googlePollTimer: number = -1;
  private googlePollInFlight: boolean = false;
  private googlePollFailures: number = 0;

  private slug: string = '';
  private scroller: Scroller = new Scroller();
  private lastScrollSyncAt: number = 0;

  private abilityContext(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  aboutToAppear(): void {
    const params = this.getUIContext().getRouter().getParams() as DetailRouteParams | undefined;
    this.slug = params?.slug ?? '';
    this.hasDevToken = QmartApi.hasDevToken();
    this.loadDetail();
  }

  aboutToDisappear(): void {
    this.pageVisible = false;
    this.stopGooglePolling();
  }

  onPageShow(): void {
    this.pageVisible = true;
    this.hasDevToken = QmartApi.hasDevToken();
    if (this.googleTx) {
      this.pollInlineGoogleOnce(false);
    }
  }

  onPageHide(): void {
    this.pageVisible = false;
  }

  onBackPress(): boolean {
    if (this.previewImages.length > 0) {
      this.closeImagePreview();
      return true;
    }
    if (this.showStoreLinksModal) {
      this.showStoreLinksModal = false;
      return true;
    }
    if (this.showMediaModal) {
      this.showMediaModal = false;
      return true;
    }
    if (this.showClaimModal) {
      this.showClaimModal = false;
      return true;
    }
    if (this.showReviewModal) {
      this.showReviewModal = false;
      return true;
    }
    return false;
  }

  private isStaffSession(): boolean {
    return this.hasDevToken && QmartApi.isStaffUser();
  }

  private canEditStoreLinks(): boolean {
    if (!this.hasDevToken || !this.app) {
      return false;
    }
    const dev = QmartApi.getDevUser();
    if (!dev) {
      return false;
    }
    if (dev.role === 'admin' || dev.role === 'volunteer') {
      return true;
    }
    return dev.display_name === this.app.developer_name || dev.username === this.app.developer_name;
  }

  private openStoreLinksModal(): void {
    if (!this.app) {
      return;
    }
    this.editAppGalleryUrl = this.app.appgallery_url ?? '';
    this.editAppTestUrl = this.app.apptest_url ?? '';
    this.storeLinksMessage = '';
    this.showStoreLinksModal = true;
  }

  private async handleSaveStoreLinks(): Promise<void> {
    if (!this.app || this.storeLinksBusy) {
      return;
    }
    this.storeLinksBusy = true;
    this.storeLinksMessage = '';
    try {
      const updated = await QmartApi.updateAppStoreLinks(
        this.app.id,
        this.editAppGalleryUrl,
        this.editAppTestUrl
      );
      this.app = updated;
      this.editAppGalleryUrl = updated.appgallery_url ?? '';
      this.editAppTestUrl = updated.apptest_url ?? '';
      this.showStoreLinksModal = false;
      promptAction.showToast({ message: QmartI18n.t('store_links_saved_toast', this.locale) });
    } catch (err) {
      this.storeLinksMessage = String(err);
    } finally {
      this.storeLinksBusy = false;
    }
  }

  private resolvedHeroCoverUrl(): string {
    if (!this.app) {
      return '';
    }
    const hero = (this.app.hero_cover_url ?? '').trim();
    if (hero.length > 0) {
      return hero;
    }
    return (this.app.featured_cover_url ?? '').trim();
  }

  private hasHeroBackdrop(): boolean {
    return this.app !== undefined && this.resolvedHeroCoverUrl().length > 0;
  }

  private isWideScreen(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private heroBackdropHeight(): number {
    if (this.isWideScreen()) {
      return this.statusBarInset + ((this.windowHeight > 0 && this.windowHeight < 500) ? 248 : 312);
    }
    return this.statusBarInset + 278;
  }

  private heroThemeColor(): string {
    return safeThemeHex(this.app?.theme_color, this.accentColor);
  }

  private heroButtonColor(): string {
    return readableButtonHex(this.heroThemeColor());
  }

  private primaryOfficialCtaLabel(): string {
    const isZh = (this.locale || 'zh-Hans').toLowerCase().startsWith('zh');
    if (OpenCoreStoreActions.hasAppGallery(this.app)) {
      return isZh ? '在华为应用市场打开 (AppGallery)' : 'Open in Huawei AppGallery';
    }
    if (OpenCoreStoreActions.hasAppTest(this.app)) {
      return isZh ? '参与华为应用邀测 (AppTest)' : 'Open in Huawei AppTest';
    }
    return isZh ? '当前区域暂无官方获取渠道' : 'Unavailable in current region';
  }

  private async loadDetail(): Promise<void> {
    if (this.slug.length === 0) {
      this.loading = false;
      this.errorText = QmartI18n.t('detail_missing_slug', this.locale);
      return;
    }
    this.loading = true;
    this.errorText = '';
    try {
      const detail = await QmartApi.getAppDetail(this.slug);
      this.app = detail;
      const devices: string[] = this.isWideScreen()
        ? ['tablet', 'pc_2in1', 'phone']
        : ['phone', 'tablet', 'pc_2in1'];
      for (let i = 0; i < devices.length; i++) {
        const shots = detail.screenshots[devices[i]];
        if (shots && shots.length > 0) {
          this.deviceTab = devices[i];
          break;
        }
      }
      this.loadExtras();
      this.probeCrowdsourcedUpdateHint(detail);
    } catch (err) {
      this.errorText = QmartI18n.tf('detail_load_failed', { 'err': String(err) }, this.locale);
    } finally {
      this.loading = false;
    }
  }

  private hasKnownReleaseTag(detail: QmartAppDetail, tag: string): boolean {
    const clean = tag.trim();
    if (clean.length === 0) {
      return false;
    }
    for (let i = 0; i < detail.releases.length; i++) {
      if ((detail.releases[i].tag_name || '').trim() === clean) {
        return true;
      }
    }
    return false;
  }

  private async probeCrowdsourcedUpdateHint(detail: QmartAppDetail): Promise<void> {
    const repo = (detail.github_repo || '').trim();
    if (repo.length === 0) {
      return;
    }
    const now = Date.now();
    if (!this.appForeground || (now - lastGlobalDetailHintProbeAt) < GLOBAL_DETAIL_HINT_COOLDOWN_MS) {
      return;
    }
    const lastProbe = recentDetailHintProbeAt.get(detail.slug) ?? 0;
    if (now - lastProbe < DETAIL_HINT_PROBE_TTL_MS) {
      return;
    }
    lastGlobalDetailHintProbeAt = now;
    recentDetailHintProbeAt.set(detail.slug, now);
    try {
      const observedTag = await QmartApi.probeGitHubLatestTag(repo, detail.release_tag_prefix || '');
      if (observedTag.length === 0 || this.hasKnownReleaseTag(detail, observedTag)) {
        return;
      }
      const clientId = await QmartUpdateService.getOrCreateClientId(this.abilityContext());
      const res = await QmartApi.reportAppUpdateHint(detail.slug, observedTag, 'native_detail', clientId);
      if (res.updated && this.pageVisible && this.app && this.app.slug === detail.slug) {
        this.app = res.app;
        promptAction.showToast({
          message: QmartI18n.tf('detail_new_version_found', { 'version': res.latest_version }, this.locale)
        });
      }
    } catch (_) {
      // Passive crowdsourced probe is strictly best-effort and silent on network error
    }
  }

  private async handleRefreshAndCheckUpdate(forceCheck: boolean = true): Promise<void> {
    if (this.slug.length === 0) {
      return;
    }
    this.checkingUpdate = true;
    try {
      const curApp = this.app;
      const repo = (curApp?.github_repo || '').trim();
      if (curApp && repo.length > 0) {
        // First probe GitHub on the user's own device IP (zero server API quota!)
        const observedTag = await QmartApi.probeGitHubLatestTag(repo, curApp.release_tag_prefix || '');
        if (observedTag.length > 0) {
          recentDetailHintProbeAt.set(curApp.slug, Date.now());
          if (this.hasKnownReleaseTag(curApp, observedTag)) {
            await this.loadDetail();
            const curVer = this.latestRelease()?.version_name || '';
            promptAction.showToast({
              message: `${QmartI18n.t('detail_up_to_date', this.locale)}${curVer ? ' (v' + curVer + ')' : ''}`
            });
            return;
          }
          // Novel tag observed! Report hint -> server verifies authoritatively & broadcasts MeoW/WebPush
          const clientId = await QmartUpdateService.getOrCreateClientId(this.abilityContext());
          const hintRes = await QmartApi.reportAppUpdateHint(curApp.slug, observedTag, 'native_refresh', clientId);
          this.app = hintRes.app;
          this.loadExtras();
          if (hintRes.updated) {
            promptAction.showToast({
              message: QmartI18n.tf('detail_new_version_found', { 'version': hintRes.latest_version }, this.locale)
            });
          } else {
            promptAction.showToast({
              message: `${QmartI18n.t('detail_up_to_date', this.locale)}${hintRes.latest_version ? ' (v' + hintRes.latest_version + ')' : ''}`
            });
          }
          return;
        }
      }

      // Fallback when device cannot reach GitHub directly: server runs zero-quota check + web fallback
      const res = await QmartApi.checkAppUpdateNow(this.slug, forceCheck);
      this.app = res.app;
      this.loadExtras();
      if (res.updated) {
        promptAction.showToast({ message: QmartI18n.tf('detail_new_version_found', { 'version': res.latest_version }, this.locale) });
      } else {
        promptAction.showToast({ message: `${QmartI18n.t('detail_up_to_date', this.locale)}${res.latest_version ? ' (v' + res.latest_version + ')' : ''}` });
      }
    } catch (_err) {
      await this.loadDetail();
    } finally {
      this.checkingUpdate = false;
      this.refreshingDetail = false;
    }
  }

  private async loadExtras(): Promise<void> {
    try {
      this.reviewsSummary = await QmartApi.getAppReviews(this.slug);
    } catch (_e) {
      // non-fatal
    }
    try {
      const rel = await QmartApi.getAppRelated(this.slug, 'all');
      rel.related_collections = OpenCoreStoreActions.filterEligibleExploreCards(rel.related_collections);
      this.related = rel;
    } catch (_e) {
      // non-fatal
    }
  }

  private latestRelease(): QmartReleaseItem | undefined {
    if (!this.app || this.app.releases.length === 0) {
      return undefined;
    }
    return this.app.releases[0];
  }

  private visibleReleases(): QmartReleaseItem[] {
    if (!this.app) {
      return [];
    }
    return this.showAllReleases ? this.app.releases : this.app.releases.slice(0, 5);
  }

  private async handlePrimaryAction(): Promise<void> {
    if (!this.app) {
      return;
    }
    this.errorText = '';
    await OpenCoreStoreActions.openAppOfficialChannel(this.abilityContext(), this.app, this.locale);
  }

  private openReleaseSource(rel: QmartReleaseItem): void {
    const repo = (this.app?.github_repo ?? '').trim().replace(/^https?:\/\/github\.com\//i, '').replace(/\/+$/, '');
    if (repo.length > 0 && repo.includes('/')) {
      const tagPart = (rel.tag_name ?? '').trim();
      const url = tagPart.length > 0
        ? `https://github.com/${repo}/releases/tag/${encodeURIComponent(tagPart)}`
        : `https://github.com/${repo}/releases`;
      this.openExternalStoreUrl(url);
      return;
    }
    this.handlePrimaryAction();
  }

  private async openClaimModal(): Promise<void> {
    this.showClaimModal = true;
    this.claimMessage = '';
    this.hasDevToken = QmartApi.hasDevToken();
    try {
      const status = await QmartApi.getClaimStatus(this.slug);
      this.claimStatus = status;
      if (status.supported_methods.length > 0) {
        this.claimMethod = status.supported_methods[0];
      }
    } catch (err) {
      this.claimMessage = QmartI18n.tf('claim_status_failed', { 'err': String(err) }, this.locale);
    }
  }

  private stopGooglePolling(): void {
    if (this.googlePollTimer !== -1) {
      clearInterval(this.googlePollTimer);
      this.googlePollTimer = -1;
    }
    this.googlePollInFlight = false;
    this.googlePollFailures = 0;
    this.googleTx = undefined;
  }

  private onForegroundStateChanged(): void {
    if (!this.appForeground) {
      if (this.googlePollTimer !== -1) {
        clearInterval(this.googlePollTimer);
        this.googlePollTimer = -1;
      }
    } else if (this.googleTx && this.googlePollTimer === -1) {
      this.pollInlineGoogleOnce(false);
      this.googlePollTimer = setInterval(() => {
        if (this.appForeground) {
          this.pollInlineGoogleOnce(false);
        }
      }, 3000);
    }
  }

  private onAppForeground(): void {
    if (this.googleTx) {
      this.pollInlineGoogleOnce(false);
    }
  }

  private async pollInlineGoogleOnce(manual: boolean): Promise<void> {
    if (!this.googleTx || this.googlePollInFlight) {
      return;
    }
    if (this.googleTx.expires_at > 0 && Date.now() > this.googleTx.expires_at + 10000) {
      this.stopGooglePolling();
      const msg = QmartI18n.t('auth_google_timeout', this.locale);
      this.claimMessage = msg;
      this.reviewMessage = msg;
      return;
    }
    this.googlePollInFlight = true;
    try {
      const poll = await QmartApi.pollGoogleLogin(this.googleTx.transaction_id);
      this.googlePollFailures = 0;
      if (poll.status === 'complete' && poll.access_token && poll.user) {
        this.stopGooglePolling();
        await QmartApi.saveDevSession(this.abilityContext(), poll.access_token, poll.user);
        this.hasDevToken = true;
        this.claimMessage = '';
        this.reviewMessage = '';
        promptAction.showToast({ message: QmartI18n.t('auth_google_success', this.locale) });
      } else if (manual) {
        promptAction.showToast({ message: QmartI18n.t('auth_google_pending', this.locale) });
      }
    } catch (err) {
      const msg = String(err);
      this.googlePollFailures += 1;
      const low = msg.toLowerCase();
      const terminal = low.indexOf('expired') >= 0 || low.indexOf('not found') >= 0 || low.indexOf('cancel') >= 0 ||
        msg.indexOf('400') >= 0 || msg.indexOf('404') >= 0;
      if (terminal || this.googlePollFailures >= 20) {
        this.stopGooglePolling();
        this.claimMessage = msg;
        this.reviewMessage = msg;
      }
    } finally {
      this.googlePollInFlight = false;
    }
  }

  private async handleInlineGoogleLogin(): Promise<void> {
    if (this.loginBusy) {
      return;
    }
    this.loginBusy = true;
    this.claimMessage = '';
    this.reviewMessage = '';
    this.stopGooglePolling();
    try {
      const started = await QmartApi.startGoogleLogin();
      this.googleTx = started;
      await this.abilityContext().startAbility({
        action: 'ohos.want.action.viewData',
        uri: started.authorization_url
      });
      this.claimMessage = QmartI18n.t('auth_google_opened', this.locale);
      this.reviewMessage = this.claimMessage;
      this.googlePollTimer = setInterval(() => {
        this.pollInlineGoogleOnce(false);
      }, 2500);
    } catch (err) {
      const msg = String(err);
      this.claimMessage = msg;
      this.reviewMessage = msg;
    } finally {
      this.loginBusy = false;
    }
  }

  private async handleInlineLogin(): Promise<void> {
    if (this.loginEmail.trim().length === 0 || this.loginPassword.length < 8) {
      promptAction.showToast({ message: QmartI18n.t('auth_invalid_input', this.locale) });
      return;
    }
    this.loginBusy = true;
    this.claimMessage = '';
    this.reviewMessage = '';
    try {
      const res = this.loginMode === 'register'
        ? await QmartApi.registerDeveloper(
          this.loginEmail.trim(),
          this.loginUsername.trim() || this.loginEmail.trim().split('@')[0].replace(/[^a-zA-Z0-9_-]/g, ''),
          this.loginDisplayName.trim() || this.loginEmail.trim().split('@')[0],
          this.loginPassword
        )
        : await QmartApi.loginDeveloper(this.loginEmail.trim(), this.loginPassword);
      await QmartApi.saveDevSession(this.abilityContext(), res.access_token, res.user);
      this.hasDevToken = true;
      promptAction.showToast({
        message: this.loginMode === 'register'
          ? QmartI18n.t('auth_register_ok', this.locale)
          : QmartI18n.t('auth_login_ok', this.locale)
      });
    } catch (err) {
      const text = String(err);
      this.claimMessage = text;
      this.reviewMessage = text;
    } finally {
      this.loginBusy = false;
    }
  }

  private async handleStartClaim(): Promise<void> {
    if (!this.app) {
      return;
    }
    this.claimBusy = true;
    this.claimMessage = '';
    try {
      this.activeClaim = await QmartApi.createAppClaim(this.app.id, this.claimMethod, this.claimProofDetail);
      this.claimMessage = QmartI18n.t('claim_challenge_created', this.locale);
    } catch (err) {
      this.claimMessage = String(err);
    } finally {
      this.claimBusy = false;
    }
  }

  private async handleVerifyClaim(): Promise<void> {
    if (!this.activeClaim) {
      return;
    }
    this.claimBusy = true;
    this.claimMessage = '';
    try {
      const verified = await QmartApi.verifyAppClaim(
        this.activeClaim.id,
        this.claimProofDetail.trim().length > 0 ? this.claimProofDetail.trim() : undefined
      );
      this.activeClaim = verified;
      if (verified.status === 'approved') {
        this.claimMessage = QmartI18n.t('claim_approved_toast', this.locale);
        await this.loadDetail();
      } else {
        this.claimMessage = QmartI18n.t('claim_pending_toast', this.locale);
      }
    } catch (err) {
      this.claimMessage = String(err);
    } finally {
      this.claimBusy = false;
    }
  }

  private copyChallengeToken(token: string): void {
    try {
      const data = pasteboard.createData(pasteboard.MIMETYPE_TEXT_PLAIN, token);
      pasteboard.getSystemPasteboard().setData(data);
      promptAction.showToast({ message: QmartI18n.t('claim_copied', this.locale) });
    } catch (_e) {
      promptAction.showToast({ message: token });
    }
  }

  private async handleSubmitReview(): Promise<void> {
    if (!this.app) {
      return;
    }
    this.reviewBusy = true;
    this.reviewMessage = '';
    try {
      await QmartApi.submitAppReview(this.app.slug, {
        rating: this.reviewStars,
        title: this.reviewTitle.trim(),
        content: this.reviewContent.trim(),
        device_type: this.deviceTab,
        app_version: this.latestRelease()?.version_name ?? ''
      });
      this.reviewTitle = '';
      this.reviewContent = '';
      this.showReviewModal = false;
      promptAction.showToast({ message: QmartI18n.t('review_submitted_toast', this.locale) });
      await this.loadDetail();
    } catch (err) {
      this.reviewMessage = String(err);
    } finally {
      this.reviewBusy = false;
    }
  }

  private claimMethodLabel(method: string): string {
    if (method === 'github_file') {
      return QmartI18n.t('claim_method_github', this.locale);
    }
    if (method === 'github_release') {
      return 'GitHub Release';
    }
    if (method === 'dns_txt') {
      return QmartI18n.t('claim_method_dns', this.locale);
    }
    if (method === 'hap_cert') {
      return QmartI18n.t('claim_method_cert', this.locale);
    }
    return QmartI18n.t('claim_method_manual', this.locale);
  }

  private starDistributionPercent(star: number): number {
    if (!this.reviewsSummary || this.reviewsSummary.user_rating_count <= 0) {
      return 0;
    }
    const cnt = this.reviewsSummary.distribution[String(star)] ?? 0;
    return Math.round((cnt / this.reviewsSummary.user_rating_count) * 100);
  }

  private starString(n: number): string {
    const filled = Math.max(0, Math.min(5, Math.round(n)));
    let out = '';
    for (let i = 0; i < 5; i++) {
      out += i < filled ? '★' : '☆';
    }
    return out;
  }

  private currentShots(): QmartMediaItem[] {
    if (!this.app) {
      return [];
    }
    return this.app.screenshots[this.deviceTab] ?? [];
  }

  private openImagePreview(urls: string[], startIndex: number): void {
    if (urls.length === 0) {
      return;
    }
    const safeIdx: number = Math.max(0, Math.min(startIndex, urls.length - 1));
    this.previewIndex = safeIdx;
    this.previewImages = urls;
  }

  private closeImagePreview(): void {
    this.previewImages = [];
    this.previewIndex = 0;
  }

  private deviceLabel(code: string): string {
    if (code === 'tablet') {
      return QmartI18n.t('device_tablet', this.locale);
    }
    if (code === 'pc_2in1') {
      return 'PC / 2in1';
    }
    return QmartI18n.t('device_phone', this.locale);
  }

  private isLandscapeDevice(): boolean {
    return this.deviceTab === 'tablet' || this.deviceTab === 'pc_2in1';
  }

  private openOtherApp(slug: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartDetail',
      params: { slug: slug }
    }).catch(() => {});
  }

  private openExternalStoreUrl(rawUrl?: string): void {
    const url = (rawUrl ?? '').trim();
    if (url.length === 0) {
      return;
    }
    this.abilityContext().startAbility({
      action: 'ohos.want.action.viewData',
      entities: ['entity.system.browsable'],
      uri: url
    }).catch(() => {
      promptAction.showToast({ message: QmartI18n.t('detail_open_external_failed', this.locale) });
    });
  }

  private openStoryCard(card: QmartExploreCard): void {
    const slugs = card.apps.map((a: QmartAppSummary) => a.slug).join(',');
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartStoryDetail',
      params: {
        cardId: card.id,
        title: card.title,
        slugs: slugs
      }
    }).catch(() => {});
  }

  @Builder
  private MetaColumn(topLabel: string, mainValue: string, bottomLabel: string) {
    Column({ space: 4 }) {
      Text(topLabel)
        .fontSize(11)
        .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
        .maxLines(1)
      Text(mainValue)
        .fontSize(18)
        .fontWeight(FontWeight.Bold)
        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
      Text(bottomLabel)
        .fontSize(11)
        .fontColor(this.darkMode ? '#8E8E93' : '#8E95A2')
        .maxLines(1)
    }
    .layoutWeight(1)
    .alignItems(HorizontalAlign.Center)
    .padding({ left: 4, right: 4 })
  }

  @Builder
  private InlineLoginForm() {
    Column({ space: 10 }) {
      QmartGlassButton({
        label: QmartI18n.t('google_signin', this.locale),
        symbol: $r('sys.symbol.globe_badge_heart'),
        filled: false,
        fillWidth: true,
        buttonHeight: 42,
        fontSize: 14,
        busy: this.loginBusy && this.googleTx !== undefined,
        enabledState: !this.loginBusy,
        onTap: () => this.handleInlineGoogleLogin()
      })

      Row({ space: 8 }) {
        Row() {
          QmartGlassButton({
            label: QmartI18n.t('email_signin', this.locale),
            filled: this.loginMode === 'login',
            fillWidth: true,
            buttonHeight: 34,
            fontSize: 12.5,
            onTap: () => {
              this.loginMode = 'login';
            }
          })
        }.layoutWeight(1)
        Row() {
          QmartGlassButton({
            label: QmartI18n.t('create_account', this.locale),
            filled: this.loginMode === 'register',
            fillWidth: true,
            buttonHeight: 34,
            fontSize: 12.5,
            onTap: () => {
              this.loginMode = 'register';
            }
          })
        }.layoutWeight(1)
      }
      .width('100%')

      TextInput({
        text: this.loginEmail,
        placeholder: this.loginMode === 'register'
          ? QmartI18n.t('auth_email_placeholder', this.locale)
          : QmartI18n.t('auth_account_placeholder', this.locale)
      })
        .height(42)
        .fontSize(14)
        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
        .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
        .borderRadius(12)
        .padding({ left: 12, right: 12 })
        .onChange((v: string) => {
          this.loginEmail = v;
        })

      if (this.loginMode === 'register') {
        TextInput({ text: this.loginUsername, placeholder: QmartI18n.t('auth_username_placeholder', this.locale) })
          .height(42)
          .fontSize(14)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
          .borderRadius(12)
          .padding({ left: 12, right: 12 })
          .onChange((v: string) => {
            this.loginUsername = v;
          })
        TextInput({ text: this.loginDisplayName, placeholder: QmartI18n.t('auth_display_name_placeholder', this.locale) })
          .height(42)
          .fontSize(14)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
          .borderRadius(12)
          .padding({ left: 12, right: 12 })
          .onChange((v: string) => {
            this.loginDisplayName = v;
          })
      }

      TextInput({ text: this.loginPassword, placeholder: QmartI18n.t('auth_password_placeholder', this.locale) })
        .type(InputType.Password)
        .height(42)
        .fontSize(14)
        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
        .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
        .borderRadius(12)
        .padding({ left: 12, right: 12 })
        .onChange((v: string) => {
          this.loginPassword = v;
        })

      QmartGlassButton({
        label: this.loginBusy
          ? QmartI18n.t('processing', this.locale)
          : (this.loginMode === 'register'
            ? QmartI18n.t('auth_create_continue', this.locale)
            : QmartI18n.t('auth_login_now', this.locale)),
        filled: true,
        fillWidth: true,
        buttonHeight: 42,
        fontSize: 14,
        busy: this.loginBusy && this.googleTx === undefined,
        enabledState: !this.loginBusy,
        onTap: () => this.handleInlineLogin()
      })
    }
    .width('100%')
  }

  @Builder
  private StoreChannelBadge(isAppGallery: boolean, url: string, onDarkBackdrop: boolean) {
    Row({ space: 4 }) {
      Image(isAppGallery ? $r('app.media.ic_appgallery') : $r('app.media.ic_apptest'))
        .width(15)
        .height(15)
        .borderRadius(3.5)
        .objectFit(ImageFit.Cover)
      Text(isAppGallery ? QmartI18n.t('detail_listed', this.locale) : 'AppTest')
        .fontSize(11)
        .fontWeight(FontWeight.Medium)
        .fontColor(
          onDarkBackdrop
            ? Color.White
            : (isAppGallery ? (this.darkMode ? '#FCA5A5' : '#C8102E') : (this.darkMode ? '#93C5FD' : '#0A59F7'))
        )
        .maxLines(1)
    }
    .height(24)
    .padding({ left: 6, right: 8 })
    .margin({ right: 6, bottom: 4 })
    .borderRadius(12)
    .backgroundColor(
      onDarkBackdrop
        ? '#450C1220'
        : (isAppGallery ? (this.darkMode ? '#3B151B' : '#FDECEF') : (this.darkMode ? '#14264A' : '#EAF2FF'))
    )
    .border({
      width: 0.7,
      color: onDarkBackdrop
        ? '#59FFFFFF'
        : (isAppGallery ? (this.darkMode ? '#59E60023' : '#33E60023') : (this.darkMode ? '#590A59F7' : '#330A59F7'))
    })
    .onClick(() => this.openExternalStoreUrl(url))
  }

  @Builder
  private HeroAppHeaderRow(onDarkBackdrop: boolean, appgalleryUrl: string, apptestUrl: string, isClaimed: boolean) {
    Row({ space: 16 }) {
      QmartAppIcon({
        iconUrl: this.app!.icon_url ?? '',
        fallbackText: this.app!.name,
        iconSize: 84,
        iconRadius: 20,
        showContour: false
      })

      Column({ space: 4 }) {
        Text(this.app!.name)
          .fontSize(22)
          .fontWeight(FontWeight.Bold)
          .fontColor(onDarkBackdrop ? Color.White : (this.darkMode ? '#F5F7FA' : '#18181B'))
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .width('100%')

        // Wrapping badge strip so AppGallery + AppTest + Verified + Edit never overflow or clip on phone
        Flex({ wrap: FlexWrap.Wrap, alignItems: ItemAlign.Center }) {
          if (appgalleryUrl.length > 0) {
            this.StoreChannelBadge(true, appgalleryUrl, onDarkBackdrop)
          }
          if (apptestUrl.length > 0) {
            this.StoreChannelBadge(false, apptestUrl, onDarkBackdrop)
          }

          if (isClaimed) {
            Row() {
              PlatinumVerifiedBadge({ compact: false })
            }
            .margin({ right: 6, bottom: 4 })
          } else {
            Row() {
              QmartGlassButton({
                label: QmartI18n.t('claim_app', this.locale),
                filled: false,
                darkSurface: onDarkBackdrop,
                buttonHeight: 24,
                fontSize: 11,
                customTint: onDarkBackdrop ? '' : this.accentColor,
                onTap: () => this.openClaimModal()
              })
            }
            .margin({ right: 6, bottom: 4 })
          }

          if (this.canEditStoreLinks() && (appgalleryUrl.trim().length === 0 || apptestUrl.trim().length === 0)) {
            Row() {
              QmartGlassButton({
                label: QmartI18n.t('store_links_edit_btn', this.locale),
                filled: false,
                darkSurface: onDarkBackdrop,
                buttonHeight: 24,
                fontSize: 11,
                customTint: onDarkBackdrop ? '' : this.accentColor,
                onTap: () => this.openStoreLinksModal()
              })
            }
            .margin({ right: 6, bottom: 4 })
          }
        }
        .width('100%')

        Text(this.app!.developer_name || QmartI18n.t('detail_dev_fallback', this.locale))
          .fontSize(13)
          .fontColor(onDarkBackdrop ? '#E5E7EB' : (this.darkMode ? '#9CA3AF' : '#666E7A'))
          .maxLines(1)
        if (this.app!.subtitle.length > 0) {
          Text(this.app!.subtitle)
            .fontSize(12)
            .fontColor(onDarkBackdrop ? '#CBD5E1' : (this.darkMode ? '#8E8E93' : '#8E95A2'))
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
  }

  build() {
    Stack({ alignContent: Alignment.TopStart }) {
      // Main full-bleed pull-to-refresh scroll surface with Qly/Qwitter top gradient blur
      Refresh({ refreshing: $$this.refreshingDetail }) {
        Scroll(this.scroller) {
          Column({ space: 0 }) {
            if (this.loading && !this.app) {
              Column({ space: 12 }) {
                LoadingProgress().width(32).height(32).color(this.accentColor)
                Text(QmartI18n.t('detail_loading', this.locale))
                  .fontSize(13)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              }
              .width('100%')
              .padding({ top: this.statusBarInset + 120, bottom: 80 })
              .alignItems(HorizontalAlign.Center)
            } else if (this.app) {
              // 1. Universal App Detail Top Background Hero (Custom or Auto-Generated Artwork + Smooth Theme Scrim!)
              if (this.hasHeroBackdrop()) {
                Stack({ alignContent: Alignment.BottomStart }) {
                  Image(QmartApi.resolveUrl(this.resolvedHeroCoverUrl()))
                    .width('100%')
                    .height(this.heroBackdropHeight())
                    .sourceSize({ width: 960, height: 540 })
                    .syncLoad(false)
                    .autoResize(true)
                    .objectFit(ImageFit.Cover)

                  // Smooth Theme-Color Gradient Mask Overlay melting naturally into page surface
                  Column()
                    .width('100%')
                    .height(this.heroBackdropHeight())
                    .linearGradient({
                      angle: 180,
                      colors: [
                        [withAlphaHex(this.heroThemeColor(), '24'), 0.0],
                        [withAlphaHex(this.heroThemeColor(), '8C'), 0.54],
                        [withAlphaHex(this.heroThemeColor(), 'DA'), 0.85],
                        [this.darkMode ? '#FF000000' : '#FFF1F3F5', 1.0]
                      ]
                    })

                  Column() {
                    this.HeroAppHeaderRow(
                      true,
                      this.app.appgallery_url ?? '',
                      this.app.apptest_url ?? '',
                      Boolean(this.app.is_claimed)
                    )
                  }
                  .width('100%')
                  .padding({
                    left: this.isWideScreen() ? 28 : 20,
                    right: this.isWideScreen() ? 28 : 20,
                    top: this.statusBarInset + (this.isWideScreen() ? ((this.windowHeight > 0 && this.windowHeight < 500) ? 74 : 124) : 96),
                    bottom: 22
                  })
                }
                .width('100%')
                .height(this.heroBackdropHeight())
                .clip(true)
              } else {
                // Standard Hero Header
                Column() {
                  this.HeroAppHeaderRow(
                    false,
                    this.app.appgallery_url ?? '',
                    this.app.apptest_url ?? '',
                    Boolean(this.app.is_claimed)
                  )
                }
                .width('100%')
                .padding({ left: 20, right: 20, top: this.statusBarInset + 64, bottom: 18 })
              }

              // 2. Four-Column Horizontal Metadata Strip
              Row() {
                this.MetaColumn(
                  QmartI18n.t('detail_stat_rating', this.locale),
                  `★ ${(this.app.composite_rating ?? 4.0).toFixed(1)}`,
                  QmartI18n.tf('detail_stat_reviews', { 'count': String(this.app.user_rating_count ?? 0) }, this.locale)
                )
                Divider().vertical(true).height(30).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#DCDFE6')
                this.MetaColumn(
                  QmartI18n.t('install', this.locale),
                  String(this.app.download_count),
                  QmartI18n.t('detail_stat_downloads', this.locale)
                )
                Divider().vertical(true).height(30).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#DCDFE6')
                this.MetaColumn(
                  QmartI18n.t('detail_stat_size', this.locale),
                  this.latestRelease() ? formatQmartBytes(this.latestRelease()!.asset_size) : '-',
                  (this.latestRelease()?.package_kind ?? 'hap').toUpperCase()
                )
                Divider().vertical(true).height(30).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#DCDFE6')
                this.MetaColumn(
                  QmartI18n.t('detail_stat_category', this.locale),
                  QmartI18n.tCategory(this.app.category, this.locale),
                  formatQmartMinApi(this.app.min_api_version)
                )
              }
              .width('100%')
              .padding({ left: 12, right: 12, top: 8, bottom: 16 })

              // 2.5 Prominent Official Store Channel Bar (AppGallery / AppTest one-tap jump tags)
              if ((this.app.appgallery_url ?? '').length > 0 || (this.app.apptest_url ?? '').length > 0) {
                Flex({ wrap: FlexWrap.Wrap, alignItems: ItemAlign.Center }) {
                  if ((this.app.appgallery_url ?? '').length > 0) {
                    Row({ space: 6 }) {
                      Image($r('app.media.ic_appgallery'))
                        .width(18)
                        .height(18)
                        .borderRadius(4.5)
                        .objectFit(ImageFit.Cover)
                      Text(QmartI18n.t('detail_channel_appgallery', this.locale))
                        .fontSize(12.5)
                        .fontWeight(FontWeight.Medium)
                        .fontColor(this.darkMode ? '#FCA5A5' : '#C8102E')
                        .maxLines(1)
                      SymbolGlyph($r('sys.symbol.arrow_up_right'))
                        .fontSize(12)
                        .fontColor([this.darkMode ? '#FCA5A5' : '#C8102E'])
                    }
                    .height(34)
                    .padding({ left: 10, right: 12 })
                    .margin({ right: 8, bottom: 8 })
                    .borderRadius(17)
                    .backgroundColor(this.darkMode ? '#33151B' : '#FDECEF')
                    .border({ width: 0.7, color: this.darkMode ? '#59E60023' : '#33E60023' })
                    .onClick(() => this.openExternalStoreUrl(this.app!.appgallery_url))
                  }

                  if ((this.app.apptest_url ?? '').length > 0) {
                    Row({ space: 6 }) {
                      Image($r('app.media.ic_apptest'))
                        .width(18)
                        .height(18)
                        .borderRadius(4.5)
                        .objectFit(ImageFit.Cover)
                      Text(QmartI18n.t('detail_channel_apptest', this.locale))
                        .fontSize(12.5)
                        .fontWeight(FontWeight.Medium)
                        .fontColor(this.darkMode ? '#93C5FD' : '#0A59F7')
                        .maxLines(1)
                      SymbolGlyph($r('sys.symbol.arrow_up_right'))
                        .fontSize(12)
                        .fontColor([this.darkMode ? '#93C5FD' : '#0A59F7'])
                    }
                    .height(34)
                    .padding({ left: 10, right: 12 })
                    .margin({ right: 8, bottom: 8 })
                    .borderRadius(17)
                    .backgroundColor(this.darkMode ? '#14264A' : '#EAF2FF')
                    .border({ width: 0.7, color: this.darkMode ? '#590A59F7' : '#330A59F7' })
                    .onClick(() => this.openExternalStoreUrl(this.app!.apptest_url))
                  }
                }
                .width('100%')
                .padding({ left: 18, right: 18, bottom: 12 })
              }

              // 2.6 Community Volunteer / Admin Quick Management Bar (Store Links + Screenshots / Icon / Hero Cover)
              if (this.isStaffSession()) {
                Column({ space: 10 }) {
                  Row({ space: 8 }) {
                    SymbolGlyph($r('sys.symbol.checkmark_shield_fill'))
                      .fontSize(15)
                      .fontColor([this.accentColor])
                    Text(QmartApi.isAdminUser() ? I18n.t('管理员快捷维护') : I18n.t('社区志愿者快捷维护'))
                      .fontSize(13)
                      .fontWeight(FontWeight.Bold)
                      .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                      .layoutWeight(1)
                    Text(I18n.t('不影响原归属'))
                      .fontSize(11)
                      .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                  }
                  .width('100%')

                  Row({ space: 8 }) {
                    Row() {
                      QmartGlassButton({
                        label: I18n.t('设置商店 / AppTest 链接'),
                        symbol: $r('sys.symbol.link'),
                        filled: false,
                        fillWidth: true,
                        buttonHeight: 36,
                        fontSize: 12.5,
                        customTint: this.accentColor,
                        onTap: () => this.openStoreLinksModal()
                      })
                    }.layoutWeight(1)

                    Row() {
                      QmartGlassButton({
                        label: I18n.t('图片 / 图标 / 背景'),
                        symbol: $r('sys.symbol.picture'),
                        filled: true,
                        fillWidth: true,
                        buttonHeight: 36,
                        fontSize: 12.5,
                        onTap: () => {
                          this.showMediaModal = true;
                        }
                      })
                    }.layoutWeight(1)
                  }
                  .width('100%')
                }
                .width('calc(100% - 32vp)')
                .margin({ left: 16, right: 16, bottom: 14 })
                .padding(14)
                .backgroundColor(this.darkMode ? '#181D2B' : '#F0F6FF')
                .border({ width: 0.7, color: this.darkMode ? '#330A59F7' : '#260A59F7' })
                .borderRadius(16)
              }

              // Inline error banner
              if (this.errorText.length > 0) {
                Row({ space: 10 }) {
                  SymbolGlyph($r('sys.symbol.exclamationmark_circle'))
                    .fontSize(18)
                    .fontColor(['#D93025'])
                  Text(this.errorText)
                    .fontSize(12)
                    .lineHeight(18)
                    .fontColor('#D93025')
                    .layoutWeight(1)
                }
                .width('calc(100% - 32vp)')
                .margin({ left: 16, right: 16, bottom: 16 })
                .padding({ left: 14, right: 14, top: 10, bottom: 10 })
                .backgroundColor(this.darkMode ? '#331A1A' : '#FEF2F2')
                .borderRadius(14)
              }

              // 3. Edge-to-Edge Screenshot Carousel
              if (this.currentShots().length > 0) {
                Scroll() {
                  Row({ space: 12 }) {
                    ForEach(this.currentShots(), (shot: QmartMediaItem, shotIdx: number) => {
                      Image(QmartApi.resolveUrl(shot.url))
                        .width(this.isLandscapeDevice() ? 312 : 196)
                        .height(this.isLandscapeDevice() ? 204 : 368)
                        .sourceSize(this.isLandscapeDevice() ? { width: 840, height: 540 } : { width: 540, height: 960 })
                        .syncLoad(false)
                        .autoResize(true)
                        .borderRadius(18)
                        .objectFit(ImageFit.Cover)
                        .backgroundColor(this.darkMode ? '#1C1C1E' : '#FFFFFF')
                        .border({ width: 0.5, color: this.darkMode ? '#2C2C2E' : '#14000000' })
                        .onClick(() => {
                          const urls: string[] = this.currentShots().map((item: QmartMediaItem) =>
                            QmartApi.resolveUrl(item.url)
                          );
                          this.openImagePreview(urls, shotIdx);
                        })
                    }, (shot: QmartMediaItem) => `detail-shot-${shot.id}`)
                  }
                  .alignItems(VerticalAlign.Top)
                  .padding({ left: 20, right: 20, bottom: 4 })
                }
                .align(Alignment.TopStart)
                .scrollable(ScrollDirection.Horizontal)
                .scrollSnap({
                  snapAlign: ScrollSnapAlign.START,
                  snapPagination: this.isLandscapeDevice() ? 324 : 208,
                  enableSnapToStart: true,
                  enableSnapToEnd: true
                })
                .friction(0.75)
                .scrollBar(BarState.Off)
                .width('100%')
              }

              // 4. Device Form-Factor Strip (lightweight native capsules inside Scroll)
              Row({ space: 10 }) {
                ForEach(['phone', 'tablet', 'pc_2in1'], (dev: string) => {
                  Button({ type: ButtonType.Capsule, stateEffect: true }) {
                    Row({ space: 6 }) {
                      SymbolGlyph(
                        dev === 'tablet'
                          ? $r('sys.symbol.pad')
                          : (dev === 'pc_2in1' ? $r('sys.symbol.computer') : $r('sys.symbol.phone_1'))
                      )
                        .fontSize(15)
                        .fontColor([this.deviceTab === dev ? Color.White : (this.darkMode ? '#E5E7EB' : '#18181B')])
                      Text(this.deviceLabel(dev))
                        .fontSize(13)
                        .fontWeight(FontWeight.Medium)
                        .fontColor(this.deviceTab === dev ? Color.White : (this.darkMode ? '#E5E7EB' : '#18181B'))
                        .maxLines(1)
                    }
                    .alignItems(VerticalAlign.Center)
                  }
                  .height(34)
                  .padding({ left: 14, right: 14 })
                  .backgroundColor(this.deviceTab === dev ? this.accentColor : (this.darkMode ? '#1C1C1E' : Color.White))
                  .border({
                    width: 0.6,
                    color: this.deviceTab === dev ? this.accentColor : (this.darkMode ? '#2C2C2E' : '#1A000000')
                  })
                  .onClick(() => {
                    this.deviceTab = dev;
                  })
                }, (dev: string) => dev)
              }
              .width('100%')
              .padding({ left: 16, right: 16, top: 14, bottom: 14 })

              Divider()
                .strokeWidth(0.5)
                .color(this.darkMode ? '#2C2C2E' : '#E2E5EC')
                .margin({ left: 20, right: 20 })

              // 5. App Introduction
              Column({ space: 8 }) {
                Text(
                  truncateQmartDescription(
                    this.app.description || this.app.subtitle || QmartI18n.t('detail_no_intro', this.locale),
                    1500
                  )
                )
                  .fontSize(15)
                  .lineHeight(24)
                  .fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                  .maxLines(this.introExpanded ? 120 : 4)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .width('100%')

                Row() {
                  Blank()
                  Text(this.introExpanded ? QmartI18n.t('collapse', this.locale) : QmartI18n.t('more', this.locale))
                    .fontSize(14)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(this.accentColor)
                    .padding({ top: 4, bottom: 4, left: 8 })
                    .onClick(() => {
                      this.introExpanded = !this.introExpanded;
                    })
                }
                .width('100%')
              }
              .width('100%')
              .padding({ left: 20, right: 20, top: 16, bottom: 16 })

              // 6. Version & Historical Release Information (Default latest 5, collapsed older!)
              Column({ space: 12 }) {
                Row() {
                  Text(QmartI18n.t('version_history', this.locale))
                    .fontSize(18)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .layoutWeight(1)
                  if (this.latestRelease()) {
                    Text(`v${this.latestRelease()!.version_name}`)
                      .fontSize(13)
                      .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                  }
                }
                .width('100%')

                if (this.latestRelease() && this.latestRelease()!.release_notes.length > 0) {
                  Text(truncateQmartDescription(this.latestRelease()!.release_notes, 600))
                    .fontSize(13)
                    .lineHeight(20)
                    .fontColor(this.darkMode ? '#CBD5E1' : '#4B5563')
                    .width('100%')
                }

                Column({ space: 8 }) {
                  Row() {
                    Text(QmartI18n.t('detail_bundle_name', this.locale)).fontSize(13).fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    Blank()
                    Text(this.app.bundle_name || '-').fontSize(13).fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                  }.width('100%')

                  Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')

                  Row() {
                    Text(QmartI18n.t('detail_min_api', this.locale)).fontSize(13).fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    Blank()
                    Text(formatQmartMinApi(this.app.min_api_version)).fontSize(13).fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                  }.width('100%')

                  Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')

                  Row() {
                    Text(QmartI18n.t('detail_latest_release', this.locale)).fontSize(13).fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    Blank()
                    Text(
                      this.latestRelease()
                        ? formatQmartDateTime(this.latestRelease()!.published_at || this.latestRelease()!.created_at)
                        : '-'
                    )
                      .fontSize(13)
                      .fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                  }.width('100%')

                  Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')

                  Row() {
                    Text(QmartI18n.t('detail_signing_mode', this.locale)).fontSize(13).fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    Blank()
                    Text(QmartI18n.t('detail_signing_desc', this.locale)).fontSize(13).fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                  }.width('100%')
                }
                .width('100%')
                .padding(16)
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius(20)

                // Historical releases (collapsed to latest 5 by default!)
                if (this.app.releases.length > 0) {
                  Column({ space: 0 }) {
                    ForEach(this.visibleReleases(), (rel: QmartReleaseItem, idx: number) => {
                      Column() {
                        Row({ space: 12 }) {
                          Column({ space: 3 }) {
                            Text(`v${rel.version_name} (${rel.tag_name})`)
                              .fontSize(14)
                              .fontWeight(FontWeight.Medium)
                              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                            Text(`${(rel.package_kind ?? 'hap').toUpperCase()} · ${formatQmartBytes(rel.asset_size)}`)
                              .fontSize(12)
                              .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                            Text(QmartI18n.tf('detail_published_at', { 'date': formatQmartDateTime(rel.published_at || rel.created_at) }, this.locale))
                              .fontSize(11)
                              .fontColor(this.darkMode ? '#6B7280' : '#9AA2B0')
                          }
                          .layoutWeight(1)
                          .alignItems(HorizontalAlign.Start)

                          AppGalleryPillButton({
                            label: (this.app?.github_repo ?? '').trim().length > 0
                              ? 'GitHub'
                              : OpenCoreStoreActions.pillLabel(this.app, this.locale),
                            filled: false,
                            darkSurface: false,
                            darkMode: this.darkMode,
                            onTap: () => this.openReleaseSource(rel)
                          })
                        }
                        .width('100%')
                        .padding({ top: 10, bottom: 10 })

                        if (idx < this.visibleReleases().length - 1) {
                          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')
                        }
                      }
                    }, (rel: QmartReleaseItem) => `rel-${rel.id}`)

                    if (this.app.releases.length > 5) {
                      Column() {
                        Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')
                        Row() {
                          QmartGlassButton({
                            label: this.showAllReleases
                              ? QmartI18n.t('collapse_versions', this.locale)
                              : QmartI18n.tf('detail_versions_count', {
                                  'label': QmartI18n.t('view_more_versions', this.locale),
                                  'count': String(this.app.releases.length)
                                }, this.locale),
                            filled: false,
                            fillWidth: true,
                            buttonHeight: 38,
                            fontSize: 13,
                            customTint: this.accentColor,
                            onTap: () => {
                              this.showAllReleases = !this.showAllReleases;
                            }
                          })
                        }
                        .width('100%')
                        .padding({ top: 10, bottom: 6 })
                      }
                      .width('100%')
                    }
                  }
                  .width('100%')
                  .padding({ left: 16, right: 16, top: 6, bottom: 8 })
                  .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                  .borderRadius(20)
                }
              }
              .width('100%')
              .padding({ left: 16, right: 16, top: 8, bottom: 14 })

              // 7. System Permissions Card
              if (this.app.permissions.length > 0) {
                Column({ space: 10 }) {
                  Row({ space: 6 }) {
                    SymbolGlyph($r('sys.symbol.checkmark_shield'))
                      .fontSize(18)
                      .fontColor([this.accentColor])
                    Text(QmartI18n.tf('detail_permissions_count', { 'count': String(this.app.permissions.length) }, this.locale))
                      .fontSize(18)
                      .fontWeight(FontWeight.Bold)
                      .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  }
                  .width('100%')

                  Flex({ wrap: FlexWrap.Wrap }) {
                    ForEach(this.app.permissions, (perm: QmartPermissionItem) => {
                      Text(perm.label)
                        .fontSize(12)
                        .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
                        .padding({ left: 12, right: 12, top: 6, bottom: 6 })
                        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                        .borderRadius(14)
                        .margin({ right: 8, bottom: 8 })
                    }, (perm: QmartPermissionItem) => perm.name)
                  }
                  .width('100%')
                }
                .width('100%')
                .padding({ left: 16, right: 16, top: 6, bottom: 14 })
              }

              // 8. Ratings & Reviews Section
              Column({ space: 12 }) {
                Row() {
                  Text(QmartI18n.t('ratings_reviews', this.locale))
                    .fontSize(18)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .layoutWeight(1)
                  QmartGlassButton({
                    label: QmartI18n.t('write_review', this.locale),
                    filled: false,
                    buttonHeight: 32,
                    fontSize: 12.5,
                    customTint: this.accentColor,
                    onTap: () => {
                      this.hasDevToken = QmartApi.hasDevToken();
                      this.reviewMessage = '';
                      this.showReviewModal = true;
                    }
                  })
                }
                .width('100%')

                Column({ space: 12 }) {
                  Row({ space: 16 }) {
                    Column({ space: 3 }) {
                      Text((this.reviewsSummary?.composite_rating ?? this.app.composite_rating ?? 4.0).toFixed(1))
                        .fontSize(40)
                        .fontWeight(FontWeight.Bold)
                        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                      Text(this.starString(this.reviewsSummary?.composite_rating ?? this.app.composite_rating ?? 4.0))
                        .fontSize(13)
                        .fontColor('#F59E0B')
                      Text(QmartI18n.tf('detail_user_reviews_count', {
                        'count': String(this.reviewsSummary?.user_rating_count ?? this.app.user_rating_count ?? 0)
                      }, this.locale))
                        .fontSize(11)
                        .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    }
                    .width(96)
                    .alignItems(HorizontalAlign.Center)

                    Column({ space: 5 }) {
                      ForEach([5, 4, 3, 2, 1], (star: number) => {
                        Row({ space: 6 }) {
                          Text(`${star}★`)
                            .fontSize(11)
                            .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                            .width(22)
                          Progress({
                            value: this.starDistributionPercent(star),
                            total: 100,
                            type: ProgressType.Linear
                          })
                            .layoutWeight(1)
                            .height(6)
                            .color('#F59E0B')
                            .backgroundColor(this.darkMode ? '#2C2C2E' : '#ECEEF2')
                        }
                        .width('100%')
                      }, (star: number) => `star-bar-${star}`)
                    }
                    .layoutWeight(1)
                  }
                  .width('100%')

                  if (this.reviewsSummary) {
                    Row({ space: 8 }) {
                      if (this.reviewsSummary.has_github_source) {
                        Text(QmartI18n.tf('detail_community_score', {
                          'score': this.reviewsSummary.community_rating.toFixed(1),
                          'stars': String(this.reviewsSummary.github_stars)
                        }, this.locale))
                          .fontSize(11)
                          .fontColor(this.accentColor)
                          .padding({ left: 9, right: 9, top: 4, bottom: 4 })
                          .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')
                          .borderRadius(10)
                      }
                      Text(QmartI18n.tf('detail_user_score', {
                        'score': this.reviewsSummary.user_rating_count > 0
                          ? this.reviewsSummary.user_rating_avg.toFixed(1)
                          : QmartI18n.t('detail_none_yet', this.locale)
                      }, this.locale))
                        .fontSize(11)
                        .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
                        .padding({ left: 9, right: 9, top: 4, bottom: 4 })
                        .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                        .borderRadius(10)
                    }
                    .width('100%')

                    if (this.reviewsSummary.rating_policy_note.length > 0) {
                      Text(this.reviewsSummary.rating_policy_note)
                        .fontSize(11)
                        .lineHeight(17)
                        .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                        .width('100%')
                    }
                  }
                }
                .width('100%')
                .padding(16)
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius(20)

                if (this.reviewsSummary && this.reviewsSummary.reviews.length > 0) {
                  Column({ space: 10 }) {
                    ForEach(this.reviewsSummary.reviews.slice(0, 8), (rv: QmartReviewItem) => {
                      Column({ space: 6 }) {
                        Row({ space: 8 }) {
                          Text(rv.author_name)
                            .fontSize(13)
                            .fontWeight(FontWeight.Medium)
                            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                            .layoutWeight(1)
                          Text(this.starString(rv.rating))
                            .fontSize(12)
                            .fontColor('#F59E0B')
                        }
                        .width('100%')

                        if (rv.title.length > 0) {
                          Text(rv.title)
                            .fontSize(13)
                            .fontWeight(FontWeight.Bold)
                            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                            .width('100%')
                        }
                        if (rv.content.length > 0) {
                          Text(rv.content)
                            .fontSize(13)
                            .lineHeight(19)
                            .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
                            .width('100%')
                        }
                        Text(`${rv.device_type}${rv.app_version.length > 0 ? ' · v' + rv.app_version : ''} · ${formatQmartDateTime(rv.created_at)}`)
                          .fontSize(11)
                          .fontColor(this.darkMode ? '#6B7280' : '#9AA2B0')
                          .width('100%')
                      }
                      .width('100%')
                      .padding(14)
                      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                      .borderRadius(16)
                    }, (rv: QmartReviewItem) => `rev-${rv.id}`)
                  }
                  .width('100%')
                }
              }
              .width('100%')
              .padding({ left: 16, right: 16, top: 8, bottom: 14 })

              // 9. Related Collections (tap opens rich HTML story page!)
              if (this.related && this.related.related_collections.length > 0) {
                Column({ space: 10 }) {
                  Text(QmartI18n.t('related_collections', this.locale))
                    .fontSize(18)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .padding({ left: 18, right: 18 })
                    .width('100%')

                  Scroll() {
                    Row({ space: 12 }) {
                      ForEach(this.related.related_collections, (card: QmartExploreCard) => {
                        Stack({ alignContent: Alignment.BottomStart }) {
                          Column()
                            .width(248)
                            .height(132)
                            .linearGradient({
                              angle: 135,
                              colors: [[card.accent_color || this.accentColor, 0.0], ['#0F172A', 1.0]]
                            })
                          if (card.cover_url && card.cover_url.length > 0) {
                            Image(QmartApi.resolveUrl(card.cover_url))
                              .width(248)
                              .height(132)
                              .sourceSize({ width: 520, height: 280 })
                              .syncLoad(false)
                              .autoResize(true)
                              .objectFit(ImageFit.Cover)
                              .opacity(0.45)
                          }
                          Column({ space: 3 }) {
                            Text(card.title)
                              .fontSize(15)
                              .fontWeight(FontWeight.Bold)
                              .fontColor(Color.White)
                              .maxLines(1)
                              .textOverflow({ overflow: TextOverflow.Ellipsis })
                            if (card.subtitle.length > 0) {
                              Text(card.subtitle)
                                .fontSize(11)
                                .fontColor('#CCFFFFFF')
                                .maxLines(1)
                                .textOverflow({ overflow: TextOverflow.Ellipsis })
                            }
                          }
                          .padding(14)
                          .width(248)
                          .alignItems(HorizontalAlign.Start)
                        }
                        .width(248)
                        .height(132)
                        .borderRadius(18)
                        .clip(true)
                        .onClick(() => this.openStoryCard(card))
                      }, (card: QmartExploreCard) => `rel-col-${card.id}`)
                    }
                    .alignItems(VerticalAlign.Top)
                    .padding({ left: 16, right: 16 })
                  }
                  .align(Alignment.TopStart)
                  .scrollable(ScrollDirection.Horizontal)
                  .scrollSnap({
                    snapAlign: ScrollSnapAlign.START,
                    snapPagination: 260,
                    enableSnapToStart: true,
                    enableSnapToEnd: true
                  })
                  .friction(1.25)
                  .scrollBar(BarState.Off)
                  .width('100%')
                }
                .width('100%')
                .padding({ top: 6, bottom: 10 })
              }

              // 10. More by This Developer — Full-bleed left-to-right TriadAppShelf with right peek!
              if (this.related && this.related.more_by_developer.length > 0) {
                Column() {
                  TriadAppShelf({
                    title: `${QmartI18n.t('more_by_dev', this.locale)}（${this.app.developer_name}）`,
                    apps: this.related.more_by_developer,
                    showRank: false,
                    edgeInset: 16,
                    onOpenApp: (slug: string) => this.openOtherApp(slug)
                  })
                }
                .width('100%')
                .padding({ top: 8, bottom: 10 })
              }

              // 11. Try More Similar Apps — Full-bleed left-to-right TriadAppShelf with right peek!
              if (this.related && this.related.similar_apps.length > 0) {
                Column() {
                  TriadAppShelf({
                    title: QmartI18n.t('try_more_apps', this.locale),
                    apps: this.related.similar_apps,
                    showRank: false,
                    edgeInset: 16,
                    onOpenApp: (slug: string) => this.openOtherApp(slug)
                  })
                }
                .width('100%')
                .padding({ top: 8, bottom: 10 })
              }
            } else {
              Column({ space: 12 }) {
                Text(this.errorText || QmartI18n.t('detail_not_found', this.locale))
                  .fontSize(14)
                  .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
                QmartGlassButton({
                  label: QmartI18n.t('reload', this.locale),
                  filled: true,
                  buttonHeight: 38,
                  fontSize: 13.5,
                  onTap: () => this.loadDetail()
                })
              }
              .width('100%')
              .padding({ top: this.statusBarInset + 120 })
              .alignItems(HorizontalAlign.Center)
            }
          }
          .width('100%')
          .padding({ bottom: Math.max(24, this.navigationBottomInset) + 116 })
        }
        .align(Alignment.TopStart)
        .width('100%')
        .height('100%')
        .scrollBar(BarState.Off)
        .onDidScroll(() => {
          const now = Date.now();
          if (now - this.lastScrollSyncAt < 80) {
            return;
          }
          this.lastScrollSyncAt = now;
          const y = this.scroller.currentOffset().yOffset;
          const passed = y > 96;
          if (passed !== this.scrolledPastHeader) {
            this.scrolledPastHeader = passed;
          }
        })
        .onScrollStop(() => {
          const y = this.scroller.currentOffset().yOffset;
          const passed = y > 96;
          if (passed !== this.scrolledPastHeader) {
            this.scrolledPastHeader = passed;
          }
        })
      }
      .width('100%')
      .height('100%')
      .onRefreshing(() => {
        this.handleRefreshAndCheckUpdate(true);
      })

      // Soft feathered status-bar gradient blur (NO opaque top bar background!)
      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48,
        darkSurface: this.hasHeroBackdrop() && !this.scrolledPastHeader
      })

      // Completely transparent Floating Liquid Glass Top Navigation Bar
      // Switches icons to crisp white (`darkSurface: true`) whenever sitting over a Hero cover backdrop!
      Row({ space: 12 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          darkSurface: this.hasHeroBackdrop() && !this.scrolledPastHeader,
          onTap: () => {
            this.getUIContext().getRouter().back();
          }
        })

        if (this.scrolledPastHeader && this.app) {
          Text(this.app.name)
            .fontSize(17)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        } else {
          Blank().layoutWeight(1)
        }

        QmartGlassButton({
          symbol: $r('sys.symbol.arrow_clockwise'),
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 18,
          darkSurface: this.hasHeroBackdrop() && !this.scrolledPastHeader,
          busy: this.checkingUpdate,
          onTap: () => this.handleRefreshAndCheckUpdate(true)
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.statusBarInset + 8, bottom: 8 })
      .backgroundColor(Color.Transparent)

      // Pinned Floating Bottom Official Store CTA (AppGallery / AppTest only; zero sideloading!)
      if (this.app) {
        Column({ space: 8 }) {
          Row({ space: 10 }) {
            Row() {
              QmartGlassButton({
                label: this.primaryOfficialCtaLabel(),
                filled: true,
                fillWidth: true,
                buttonHeight: 48,
                fontSize: 15,
                enabledState: OpenCoreStoreActions.preferredOfficialStoreUrl(this.app).length > 0,
                customTint: this.hasHeroBackdrop() ? this.heroButtonColor() : this.accentColor,
                onTap: () => this.handlePrimaryAction()
              })
            }
            .layoutWeight(1)

            if (OpenCoreStoreActions.hasAppGallery(this.app) && OpenCoreStoreActions.hasAppTest(this.app)) {
              Row() {
                Image($r('app.media.ic_apptest'))
                  .width(26)
                  .height(26)
                  .borderRadius(6.5)
                  .objectFit(ImageFit.Cover)
              }
              .width(54)
              .height(48)
              .borderRadius(24)
              .justifyContent(FlexAlign.Center)
              .alignItems(VerticalAlign.Center)
              .backgroundColor(this.darkMode ? '#FF1E2028' : '#FFFFFFFF')
              .border({ width: 0.8, color: this.darkMode ? '#33FFFFFF' : '#1A000000' })
              .shadow({ radius: 10, color: this.darkMode ? '#33000000' : '#14000000', offsetX: 0, offsetY: 3 })
              .onClick(() => this.openExternalStoreUrl(this.app!.apptest_url))
            }
          }
          .width('100%')
          .alignItems(VerticalAlign.Center)
        }
        .width('100%')
        .padding({
          left: 18,
          right: 18,
          top: 22,
          bottom: Math.max(14, this.navigationBottomInset + 6)
        })
        .linearGradient({
          direction: GradientDirection.Bottom,
          colors: this.darkMode
            ? [['#00000000', 0.0], ['#CC000000', 0.30], ['#F5000000', 0.60], ['#FF000000', 1.0]]
            : [['#00F1F3F5', 0.0], ['#CCF1F3F5', 0.30], ['#F5F1F3F5', 0.60], ['#FFF1F3F5', 1.0]]
        })
        .position({ x: 0, y: '100%' })
        .translate({ y: '-100%' })
      }

      // In-App Claim Application Workflow Modal
      if (this.showClaimModal && this.app) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#99000000')
            .onClick(() => {
              this.showClaimModal = false;
            })

          Scroll() {
            Column({ space: 14 }) {
              Row() {
                Text(QmartI18n.tf('claim_title', { 'name': this.app.name }, this.locale))
                  .fontSize(17)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                QmartGlassButton({
                  symbol: $r('sys.symbol.xmark'),
                  fixedWidth: 32,
                  buttonHeight: 32,
                  iconSize: 15,
                  onTap: () => {
                    this.showClaimModal = false;
                  }
                })
              }
              .width('100%')

              Text(QmartI18n.t('claim_intro', this.locale))
                .fontSize(12)
                .lineHeight(18)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                .width('100%')

              if (this.claimMessage.length > 0) {
                Text(this.claimMessage)
                  .fontSize(12)
                  .lineHeight(18)
                  .fontColor(this.accentColor)
                  .padding(10)
                  .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')
                  .borderRadius(12)
                  .width('100%')
              }

              if (!this.hasDevToken) {
                this.InlineLoginForm()
              } else {
                Flex({ wrap: FlexWrap.Wrap }) {
                  ForEach(
                    this.claimStatus?.supported_methods ?? ['github_file', 'github_release', 'manual'],
                    (m: string) => {
                      Text(this.claimMethodLabel(m))
                        .fontSize(12)
                        .fontWeight(this.claimMethod === m ? FontWeight.Medium : FontWeight.Normal)
                        .fontColor(this.claimMethod === m ? Color.White : (this.darkMode ? '#E5E7EB' : '#18181B'))
                        .padding({ left: 12, right: 12, top: 7, bottom: 7 })
                        .backgroundColor(this.claimMethod === m ? this.accentColor : (this.darkMode ? '#2C2C2E' : '#F1F3F5'))
                        .borderRadius(14)
                        .margin({ right: 8, bottom: 8 })
                        .onClick(() => {
                          this.claimMethod = m;
                          this.activeClaim = undefined;
                        })
                    },
                    (m: string) => `cm-${m}`
                  )
                }
                .width('100%')

                if (!this.activeClaim) {
                  QmartGlassButton({
                    label: this.claimBusy
                      ? QmartI18n.t('claim_generating', this.locale)
                      : QmartI18n.t('claim_generate_btn', this.locale),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 42,
                    fontSize: 14,
                    busy: this.claimBusy,
                    enabledState: !this.claimBusy,
                    onTap: () => this.handleStartClaim()
                  })
                } else {
                  Column({ space: 8 }) {
                    Row({ space: 8 }) {
                      Text(this.activeClaim.challenge_token)
                        .fontSize(13)
                        .fontWeight(FontWeight.Bold)
                        .fontColor(this.accentColor)
                        .layoutWeight(1)
                      QmartGlassButton({
                        label: QmartI18n.t('copy', this.locale),
                        filled: false,
                        buttonHeight: 30,
                        fontSize: 12,
                        customTint: this.accentColor,
                        onTap: () => {
                          if (this.activeClaim) {
                            this.copyChallengeToken(this.activeClaim.challenge_token);
                          }
                        }
                      })
                    }
                    .width('100%')

                    Text(this.activeClaim.verification_instructions)
                      .fontSize(12)
                      .lineHeight(18)
                      .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
                      .width('100%')

                    TextInput({ text: this.claimProofDetail, placeholder: QmartI18n.t('claim_proof_placeholder', this.locale) })
                      .height(40)
                      .fontSize(13)
                      .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                      .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                      .borderRadius(12)
                      .padding({ left: 12, right: 12 })
                      .onChange((v: string) => {
                        this.claimProofDetail = v;
                      })

                    QmartGlassButton({
                      label: this.claimBusy
                        ? QmartI18n.t('claim_verifying', this.locale)
                        : (this.activeClaim.status === 'pending_admin'
                          ? QmartI18n.t('claim_submitted_pending', this.locale)
                          : QmartI18n.t('claim_verify_submit', this.locale)),
                      filled: true,
                      fillWidth: true,
                      buttonHeight: 42,
                      fontSize: 14,
                      busy: this.claimBusy,
                      enabledState: !this.claimBusy && this.activeClaim.status !== 'pending_admin' && this.activeClaim.status !== 'approved',
                      onTap: () => this.handleVerifyClaim()
                    })
                  }
                  .width('100%')
                }
              }
            }
            .width('100%')
          }
          .width('90%')
          .constraintSize({ maxHeight: '78%' })
          .padding(20)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)
        }
        .width('100%')
        .height('100%')
      }

      // In-App Developer / Admin Store Links Editor Modal (AppGallery + AppTest)
      if (this.showStoreLinksModal && this.app) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#99000000')
            .onClick(() => {
              this.showStoreLinksModal = false;
            })

          Column({ space: 14 }) {
            Row() {
              Text(QmartI18n.t('store_links_modal_title', this.locale))
                .fontSize(17)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .layoutWeight(1)
              QmartGlassButton({
                symbol: $r('sys.symbol.xmark'),
                fixedWidth: 32,
                buttonHeight: 32,
                iconSize: 15,
                onTap: () => {
                  this.showStoreLinksModal = false;
                }
              })
            }
            .width('100%')

            if (this.storeLinksMessage.length > 0) {
              Text(this.storeLinksMessage)
                .fontSize(12)
                .fontColor('#D93025')
                .width('100%')
            }

            Column({ space: 6 }) {
              Text(QmartI18n.t('store_links_appgallery_label', this.locale))
                .fontSize(12)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
                .width('100%')
              TextInput({
                text: this.editAppGalleryUrl,
                placeholder: QmartI18n.t('store_links_appgallery_placeholder', this.locale)
              })
                .height(42)
                .fontSize(13)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.editAppGalleryUrl = v;
                })
            }
            .width('100%')

            Column({ space: 6 }) {
              Text(QmartI18n.t('store_links_apptest_label', this.locale))
                .fontSize(12)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
                .width('100%')
              TextInput({
                text: this.editAppTestUrl,
                placeholder: QmartI18n.t('store_links_apptest_placeholder', this.locale)
              })
                .height(42)
                .fontSize(13)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.editAppTestUrl = v;
                })
            }
            .width('100%')

            QmartGlassButton({
              label: this.storeLinksBusy
                ? QmartI18n.t('processing', this.locale)
                : QmartI18n.t('store_links_save', this.locale),
              filled: true,
              fillWidth: true,
              buttonHeight: 42,
              fontSize: 14,
              busy: this.storeLinksBusy,
              enabledState: !this.storeLinksBusy,
              onTap: () => this.handleSaveStoreLinks()
            })
          }
          .width('90%')
          .padding(20)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)
        }
        .width('100%')
        .height('100%')
      }

      // In-App Write Review Modal
      if (this.showReviewModal && this.app) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#99000000')
            .onClick(() => {
              this.showReviewModal = false;
            })

          Column({ space: 14 }) {
            Row() {
              Text(QmartI18n.tf('review_title', { 'name': this.app.name }, this.locale))
                .fontSize(17)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .layoutWeight(1)
              QmartGlassButton({
                symbol: $r('sys.symbol.xmark'),
                fixedWidth: 32,
                buttonHeight: 32,
                iconSize: 15,
                onTap: () => {
                  this.showReviewModal = false;
                }
              })
            }
            .width('100%')

            if (this.reviewMessage.length > 0) {
              Text(this.reviewMessage)
                .fontSize(12)
                .fontColor('#D93025')
                .width('100%')
            }

            if (!this.hasDevToken) {
              this.InlineLoginForm()
            } else {
              Row({ space: 10 }) {
                ForEach([1, 2, 3, 4, 5], (s: number) => {
                  Text('★')
                    .fontSize(30)
                    .fontColor(s <= this.reviewStars ? '#F59E0B' : (this.darkMode ? '#3A3A3C' : '#D1D5DB'))
                    .onClick(() => {
                      this.reviewStars = s;
                    })
                }, (s: number) => `rate-star-${s}`)
                Text(`${this.reviewStars}.0`)
                  .fontSize(16)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .margin({ left: 6 })
              }
              .width('100%')
              .justifyContent(FlexAlign.Center)

              TextInput({ text: this.reviewTitle, placeholder: QmartI18n.t('review_title_placeholder', this.locale) })
                .height(42)
                .fontSize(14)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.reviewTitle = v;
                })

              TextArea({ text: this.reviewContent, placeholder: QmartI18n.t('review_body_placeholder', this.locale) })
                .height(96)
                .fontSize(14)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#2C2C2E' : '#F1F3F5')
                .borderRadius(12)
                .padding(12)
                .onChange((v: string) => {
                  this.reviewContent = v;
                })

              QmartGlassButton({
                label: this.reviewBusy
                  ? QmartI18n.t('review_submitting', this.locale)
                  : QmartI18n.t('review_submit_btn', this.locale),
                filled: true,
                fillWidth: true,
                buttonHeight: 42,
                fontSize: 14,
                busy: this.reviewBusy,
                enabledState: !this.reviewBusy,
                onTap: () => this.handleSubmitReview()
              })
            }
          }
          .width('90%')
          .padding(20)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)
        }
        .width('100%')
        .height('100%')
      }

      // Fullscreen Screenshot Preview Lightbox
      if (this.showMediaModal && this.app) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#99000000')
            .onClick(() => {
              this.showMediaModal = false;
            })

          Column({ space: 12 }) {
            Row() {
              Column({ space: 2 }) {
                Text(I18n.t('管理应用图片与视觉素材'))
                  .fontSize(17)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                Text(this.app.name)
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
              }
              .layoutWeight(1)
              .alignItems(HorizontalAlign.Start)

              QmartGlassButton({
                symbol: $r('sys.symbol.xmark'),
                fixedWidth: 32,
                buttonHeight: 32,
                iconSize: 15,
                onTap: () => {
                  this.showMediaModal = false;
                }
              })
            }
            .width('100%')

            Scroll() {
              AppMediaManagerPanel({
                app: this.app,
                asStaff: this.isStaffSession(),
                allowIconAndHero: true,
                onAppUpdated: (updated: QmartAppDetail) => {
                  this.app = updated;
                }
              })
            }
            .constraintSize({ maxHeight: Math.max(320, this.viewportHeight * 0.72) })
            .scrollBar(BarState.Off)
            .width('100%')
          }
          .width(this.isWideScreen() ? '68%' : '92%')
          .constraintSize({ maxWidth: 620 })
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)
        }
        .width('100%')
        .height('100%')
      }

      if (this.previewImages.length > 0) {
        Stack({ alignContent: Alignment.Center }) {
          Swiper(this.previewSwiperController) {
            ForEach(this.previewImages, (imgUrl: string, idx: number) => {
              Column() {
                Image(imgUrl)
                  .width('92%')
                  .height('80%')
                  .objectFit(ImageFit.Contain)
                  .borderRadius(16)
                  .syncLoad(false)
              }
              .width('100%')
              .height('100%')
              .justifyContent(FlexAlign.Center)
              .alignItems(HorizontalAlign.Center)
              .onClick(() => {
                this.closeImagePreview();
              })
            }, (imgUrl: string, idx: number) => `preview-slide-${idx}-${imgUrl}`)
          }
          .width('100%')
          .height('100%')
          .index(this.previewIndex)
          .loop(false)
          .effectMode(EdgeEffect.Spring)
          .disableSwipe(this.previewImages.length <= 1)
          .cachedCount(1)
          .duration(260)
          .indicator(false)
          .onChange((idx: number) => {
            this.previewIndex = idx;
          })

          // Top floating counter + close button
          Row() {
            Blank().width(40)
            Blank().layoutWeight(1)
            if (this.previewImages.length > 1) {
              Text(`${this.previewIndex + 1} / ${this.previewImages.length}`)
                .fontSize(13)
                .fontWeight(FontWeight.Medium)
                .fontColor('#FFFFFF')
                .padding({ left: 14, right: 14, top: 7, bottom: 7 })
                .backgroundColor('#661C1C1E')
                .border({ width: 0.5, color: '#33FFFFFF' })
                .borderRadius(999)
            }
            Blank().layoutWeight(1)
            QmartGlassButton({
              symbol: $r('sys.symbol.xmark'),
              fixedWidth: 40,
              buttonHeight: 40,
              iconSize: 18,
              darkSurface: true,
              onTap: () => {
                this.closeImagePreview();
              }
            })
          }
          .width('100%')
          .padding({ top: this.statusBarInset + 12, left: 16, right: 16 })
          .position({ x: 0, y: 0 })
          .hitTestBehavior(HitTestMode.Transparent)

          // Wide-screen left/right arrow controls (tablet / PC / car)
          if (this.isWideScreen() && this.previewImages.length > 1) {
            Row() {
              if (this.previewIndex > 0) {
                QmartGlassButton({
                  symbol: $r('sys.symbol.chevron_left'),
                  fixedWidth: 44,
                  buttonHeight: 44,
                  iconSize: 20,
                  darkSurface: true,
                  onTap: () => {
                    this.previewSwiperController.showPrevious();
                  }
                })
              } else {
                Blank().width(44)
              }
              Blank().layoutWeight(1)
              if (this.previewIndex < this.previewImages.length - 1) {
                QmartGlassButton({
                  symbol: $r('sys.symbol.chevron_right'),
                  fixedWidth: 44,
                  buttonHeight: 44,
                  iconSize: 20,
                  darkSurface: true,
                  onTap: () => {
                    this.previewSwiperController.showNext();
                  }
                })
              } else {
                Blank().width(44)
              }
            }
            .width('100%')
            .padding({ left: 20, right: 20 })
            .hitTestBehavior(HitTestMode.Transparent)
          }

          // Bottom interactive pill dot indicator
          if (this.previewImages.length > 1) {
            Row() {
              Row({ space: 6 }) {
                ForEach(this.previewImages, (_imgUrl: string, dotIdx: number) => {
                  Row()
                    .width(dotIdx === this.previewIndex ? 20 : 7)
                    .height(7)
                    .borderRadius(4)
                    .backgroundColor(dotIdx === this.previewIndex ? '#FFFFFF' : '#59FFFFFF')
                    .onClick(() => {
                      this.previewSwiperController.changeIndex(dotIdx, true);
                    })
                }, (_imgUrl: string, dotIdx: number) => `preview-dot-${dotIdx}`)
              }
              .padding({ left: 12, right: 12, top: 8, bottom: 8 })
              .backgroundColor('#661C1C1E')
              .border({ width: 0.5, color: '#33FFFFFF' })
              .borderRadius(999)
            }
            .width('100%')
            .justifyContent(FlexAlign.Center)
            .position({ x: 0, y: '100%' })
            .markAnchor({ x: 0, y: 60 })
            .hitTestBehavior(HitTestMode.Transparent)
          }
        }
        .width('100%')
        .height('100%')
        .backgroundColor('#EB000000')
      }
    }
    .width('100%')
    .height('100%')
    .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
    .backgroundColor(this.darkMode ? '#000000' : '#F1F3F5')
    .onSizeChange((_old: SizeOptions, size: SizeOptions) => {
      const h = Number(size.height);
      if (h > 200 && Math.abs(h - this.viewportHeight) > 2) {
        this.viewportHeight = h;
      }
    })
  }
}
