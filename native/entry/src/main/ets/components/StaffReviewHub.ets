/**
 * Qmart Open Core — Volunteer & Admin Review Hub.
 *
 * Aggregates all community moderation queues in one tabbed workspace:
 *   1. Pending app listings (`apps`)
 *   2. Developer ownership claims (`claims`), enforcing server `requires_admin_only` rules
 *   3. DMCA / IP takedown notices (`takedowns`)
 *   4. Automated safety & anti-poisoning moderation alerts (`moderation`)
 *   5. Flagged user reviews (`reviews`)
 *   6. Immutable moderation audit history (`history`)
 */
import { promptAction } from '@kit.ArkUI';
import {
  formatQmartDateTime,
  QmartAdminClaimItem,
  QmartAdminFlaggedReviewItem,
  QmartAdminTakedownItem,
  QmartApi,
  QmartAppSummary,
  QmartModerationEventItem,
  QmartReviewHistoryItem,
  QmartReviewQueuesSummary
} from '../data/QmartApi';
import { I18n } from '../data/I18n';
import { QmartI18n } from '../data/QmartI18n';
import { errorText } from '../jobs/ErrorText';
import { QmartAppIcon } from './ExploreComponents';
import { QmartGlassButton } from './QmartGlassButton';

@Component
export struct StaffReviewHub {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = '#0A59F7';
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('appLanguage') appLanguage: string = 'zh';

  @Prop @Watch('onRefreshTriggerChanged') refreshTrigger: number = 0;
  onOpenAppDetail: (slug: string) => void = () => {};
  onOpenWizardForApp: (appId: number) => void = () => {};

  private onRefreshTriggerChanged(): void {
    this.loadAllQueues();
  }

  @State activeQueue: string = 'apps'; // 'apps' | 'claims' | 'takedowns' | 'moderation' | 'reviews' | 'history'
  @State loading: boolean = false;
  @State busyId: string = '';
  @State feedbackText: string = '';
  @State feedbackError: boolean = false;

  @State summary: QmartReviewQueuesSummary = {
    pending_apps_count: 0,
    pending_claims_count: 0,
    pending_moderation_count: 0,
    pending_reviews_count: 0,
    pending_takedowns_count: 0,
    total_pending_count: 0
  };
  @State pendingApps: QmartAppSummary[] = [];
  @State pendingClaims: QmartAdminClaimItem[] = [];
  @State pendingTakedowns: QmartAdminTakedownItem[] = [];
  @State moderationEvents: QmartModerationEventItem[] = [];
  @State flaggedReviews: QmartAdminFlaggedReviewItem[] = [];
  @State historyItems: QmartReviewHistoryItem[] = [];

  @State noteDrafts: Record<string, string> = {};
  private loadToken: number = 0;
  private disposed: boolean = false;

  aboutToAppear(): void {
    this.disposed = false;
    this.loadAllQueues();
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.loadToken += 1;
  }

  private getNote(key: string): string {
    return this.noteDrafts[key] ?? '';
  }

  private setNote(key: string, val: string): void {
    const next: Record<string, string> = {};
    const existingKeys = Object.keys(this.noteDrafts);
    for (let i = 0; i < existingKeys.length; i++) {
      const k = existingKeys[i];
      next[k] = this.noteDrafts[k];
    }
    next[key] = val;
    this.noteDrafts = next;
  }

  private notify(msg: string, isErr: boolean = false): void {
    if (this.disposed) {
      return;
    }
    this.feedbackText = msg;
    this.feedbackError = isErr;
    if (!isErr && msg.length > 0) {
      try {
        promptAction.showToast({ message: msg });
      } catch (_) {
        // ignore
      }
    }
  }

  async loadAllQueues(): Promise<void> {
    const token = ++this.loadToken;
    const targetQueue = this.activeQueue;
    this.loading = true;
    try {
      const sum = await QmartApi.getStaffQueuesSummary();
      if (this.disposed || token !== this.loadToken) {
        return;
      }
      this.summary = sum;
      await this.loadActiveQueueData(targetQueue, token);
    } catch (err) {
      if (!this.disposed && token === this.loadToken) {
        this.notify(errorText(err), true);
      }
    } finally {
      if (!this.disposed && token === this.loadToken) {
        this.loading = false;
      }
    }
  }

  private async loadActiveQueueData(targetQueue: string, token: number): Promise<void> {
    if (targetQueue === 'apps') {
      const rows = await QmartApi.listAdminApps('pending_review');
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.pendingApps = rows;
      }
    } else if (targetQueue === 'claims') {
      const allClaims = await QmartApi.listAdminClaims();
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.pendingClaims = allClaims.filter((c: QmartAdminClaimItem) =>
          c.status === 'pending_admin' || c.status === 'needs_more_info' || c.status === 'pending_proof'
        );
      }
    } else if (targetQueue === 'takedowns') {
      const allRows = await QmartApi.listAdminTakedowns();
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.pendingTakedowns = allRows.filter((td: QmartAdminTakedownItem) =>
          td.status === 'submitted' || td.status === 'under_review' || td.status === 'counter_notice'
        );
      }
    } else if (targetQueue === 'moderation') {
      const rows = await QmartApi.listModerationEvents(true);
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.moderationEvents = rows;
      }
    } else if (targetQueue === 'reviews') {
      const rows = await QmartApi.listFlaggedReviews(true);
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.flaggedReviews = rows;
      }
    } else if (targetQueue === 'history') {
      const hist = await QmartApi.getReviewHistory('all');
      if (!this.disposed && token === this.loadToken && this.activeQueue === targetQueue) {
        this.historyItems = hist.items;
      }
    }
  }

  private async switchQueue(queueKey: string): Promise<void> {
    this.activeQueue = queueKey;
    this.feedbackText = '';
    const token = ++this.loadToken;
    this.loading = true;
    try {
      await this.loadActiveQueueData(queueKey, token);
    } catch (err) {
      if (!this.disposed && token === this.loadToken) {
        this.notify(errorText(err), true);
      }
    } finally {
      if (!this.disposed && token === this.loadToken) {
        this.loading = false;
      }
    }
  }

  private async handleApproveApp(app: QmartAppSummary): Promise<void> {
    const noteKey = `app_${app.id}`;
    this.busyId = `app_approve_${app.id}`;
    try {
      await QmartApi.publishAppAsStaff(app.id, this.getNote(noteKey));
      if (this.disposed) {
        return;
      }
      this.notify(`${I18n.t('已审核通过并上架')}「${app.name}」`);
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleRejectApp(app: QmartAppSummary): Promise<void> {
    const noteKey = `app_${app.id}`;
    const note = this.getNote(noteKey).trim();
    if (note.length < 2) {
      this.notify(I18n.t('请先填写至少 2 个字的拒绝原因'), true);
      return;
    }
    this.busyId = `app_reject_${app.id}`;
    try {
      await QmartApi.rejectAppAsStaff(app.id, note);
      if (this.disposed) {
        return;
      }
      this.notify(`${I18n.t('已拒绝应用')}「${app.name}」`);
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleApproveClaim(claim: QmartAdminClaimItem): Promise<void> {
    if (claim.requires_admin_only === true && !QmartApi.isAdminUser()) {
      this.notify(I18n.t('仅管理员可批准此认领申请'), true);
      return;
    }
    const noteKey = `claim_${claim.id}`;
    this.busyId = `claim_approve_${claim.id}`;
    try {
      await QmartApi.approveClaimAsStaff(claim.id, this.getNote(noteKey));
      if (this.disposed) {
        return;
      }
      this.notify(`${I18n.t('已批准认领')}「${claim.app_name}」`);
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleRejectClaim(claim: QmartAdminClaimItem): Promise<void> {
    const noteKey = `claim_${claim.id}`;
    const note = this.getNote(noteKey).trim();
    this.busyId = `claim_reject_${claim.id}`;
    try {
      await QmartApi.rejectClaimAsStaff(claim.id, note || I18n.t('认领凭证核验未通过'));
      if (this.disposed) {
        return;
      }
      this.notify(`${I18n.t('已驳回认领申请')}「${claim.app_name}」`);
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleResolveTakedown(
    td: QmartAdminTakedownItem,
    decision: 'under_review' | 'taken_down' | 'rejected'
  ): Promise<void> {
    const noteKey = `td_${td.id}`;
    const note = this.getNote(noteKey).trim();
    if (decision !== 'under_review' && note.length < 2) {
      this.notify(I18n.t('请先填写至少 2 个字的处理说明'), true);
      return;
    }
    this.busyId = decision === 'under_review'
      ? `td_review_${td.id}`
      : (decision === 'taken_down' ? `td_down_${td.id}` : `td_rej_${td.id}`);
    try {
      await QmartApi.resolveTakedownAsStaff(
        td.id,
        decision,
        note || I18n.t('已受理并进入核查')
      );
      if (this.disposed) {
        return;
      }
      if (decision === 'taken_down') {
        this.notify(`${I18n.t('已按投诉下架应用')} (${td.reference_id})`);
      } else if (decision === 'rejected') {
        this.notify(`${I18n.t('已驳回该版权投诉')} (${td.reference_id})`);
      } else {
        this.notify(`${I18n.t('已标记为核查中')} (${td.reference_id})`);
      }
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleResolveModeration(ev: QmartModerationEventItem, alsoUnpublish: boolean): Promise<void> {
    const noteKey = `mod_${ev.id}`;
    const note = this.getNote(noteKey).trim();
    this.busyId = alsoUnpublish ? `mod_unpub_${ev.id}` : `mod_resolve_${ev.id}`;
    try {
      if (alsoUnpublish && ev.app_id) {
        await QmartApi.unpublishAppAsStaff(ev.app_id, note || ev.reason);
        if (this.disposed) {
          return;
        }
      }
      await QmartApi.resolveModerationEvent(
        ev.id,
        note || (alsoUnpublish ? I18n.t('已下架并闭环处理') : I18n.t('人工复核确认安全'))
      );
      if (this.disposed) {
        return;
      }
      this.notify(alsoUnpublish ? I18n.t('已下架应用并关闭安全告警') : I18n.t('安全告警已标记复核'));
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private async handleModerateReview(rev: QmartAdminFlaggedReviewItem, hide: boolean): Promise<void> {
    const noteKey = `rev_${rev.id}`;
    const note = this.getNote(noteKey).trim();
    this.busyId = hide ? `rev_hide_${rev.id}` : `rev_approve_${rev.id}`;
    try {
      if (hide) {
        await QmartApi.hideFlaggedReview(rev.id, note);
        if (this.disposed) {
          return;
        }
        this.notify(I18n.t('已隐藏该异常评论并重算评分'));
      } else {
        await QmartApi.approveFlaggedReview(rev.id, note);
        if (this.disposed) {
          return;
        }
        this.notify(I18n.t('已通过评论并清除异常标记'));
      }
      await this.loadAllQueues();
    } catch (err) {
      if (this.disposed) {
        return;
      }
      this.notify(errorText(err), true);
    } finally {
      if (this.disposed) {
        return;
      }
      this.busyId = '';
    }
  }

  private hasOfficialConfirmPill(claim: QmartAdminClaimItem): boolean {
    const status = (claim.official_confirm_status ?? '').trim();
    return status.length > 0 && status !== 'not_sent' && status !== 'not_required';
  }

  private takedownStatusLabel(status: string): string {
    if (status === 'under_review') {
      return I18n.t('核查中');
    }
    if (status === 'counter_notice') {
      return I18n.t('收到反通知');
    }
    return I18n.t('待受理');
  }

  private claimMethodLabel(method: string): string {
    if (method === 'github_file') {
      return 'GitHub File';
    }
    if (method === 'github_release') {
      return 'GitHub Release';
    }
    if (method === 'dns_txt') {
      return 'DNS TXT';
    }
    if (method === 'hap_cert') {
      return I18n.t('应用核验');
    }
    return I18n.t('人工核验');
  }

  private historyOutcomeLabel(outcome: string): string {
    if (outcome === 'approved') {
      return I18n.t('已通过');
    }
    if (outcome === 'rejected') {
      return I18n.t('已拒绝');
    }
    if (outcome === 'unpublished') {
      return I18n.t('已下架');
    }
    if (outcome === 'blocked') {
      return I18n.t('安全拦截');
    }
    return outcome;
  }

  private historyOutcomeColor(outcome: string): string {
    if (outcome === 'approved') {
      return '#0F9D58';
    }
    if (outcome === 'rejected' || outcome === 'blocked') {
      return '#DC2626';
    }
    return '#D97706';
  }

  @Builder
  private QueueChip(key: string, label: string, badgeCount: number) {
    Row({ space: 5 }) {
      Text(label)
        .fontSize(12.5)
        .fontWeight(this.activeQueue === key ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(this.activeQueue === key ? Color.White : (this.darkMode ? '#D1D5DB' : '#334155'))
      if (badgeCount > 0) {
        Text(String(badgeCount))
          .fontSize(10.5)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.activeQueue === key ? this.accentColor : Color.White)
          .padding({ left: 6, right: 6, top: 1, bottom: 1 })
          .borderRadius(9)
          .backgroundColor(this.activeQueue === key ? Color.White : '#DC2626')
      }
    }
    .padding({ left: 12, right: 12, top: 8, bottom: 8 })
    .borderRadius(14)
    .backgroundColor(this.activeQueue === key ? this.accentColor : (this.darkMode ? '#26272C' : '#F2F4F7'))
    .onClick(() => this.switchQueue(key))
  }

  build() {
    Column({ space: 12 }) {
      // Queue Selector Bar + Refresh
      Column({ space: 10 }) {
        Row({ space: 8 }) {
          Column({ space: 2 }) {
            Text(I18n.t('社区待审核队列'))
              .fontSize(16)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            Text(`${I18n.t('共')} ${this.summary.total_pending_count} ${I18n.t('项待处理')}`)
              .fontSize(12)
              .fontColor(this.summary.total_pending_count > 0 ? '#D97706' : (this.darkMode ? '#8E8E93' : '#64748B'))
          }
          .layoutWeight(1)
          .alignItems(HorizontalAlign.Start)

          QmartGlassButton({
            symbol: $r('sys.symbol.arrow_clockwise'),
            fixedWidth: 36,
            buttonHeight: 36,
            iconSize: 16,
            busy: this.loading,
            onTap: () => this.loadAllQueues()
          })
        }
        .width('100%')

        Scroll() {
          Row({ space: 8 }) {
            this.QueueChip('apps', I18n.t('上架审核'), this.summary.pending_apps_count)
            this.QueueChip('claims', I18n.t('应用认领'), this.summary.pending_claims_count)
            this.QueueChip('takedowns', I18n.t('版权投诉'), this.summary.pending_takedowns_count ?? 0)
            this.QueueChip('moderation', I18n.t('安全告警'), this.summary.pending_moderation_count)
            this.QueueChip('reviews', I18n.t('异常评论'), this.summary.pending_reviews_count)
            this.QueueChip('history', I18n.t('审核历史'), 0)
          }
          .padding({ top: 2, bottom: 2 })
        }
        .scrollable(ScrollDirection.Horizontal)
        .scrollBar(BarState.Off)
        .width('100%')
      }
      .width('100%')
      .padding(16)
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(20)

      if (this.feedbackText.length > 0) {
        Text(this.feedbackText)
          .fontSize(12.5)
          .lineHeight(18)
          .fontColor(this.feedbackError ? '#DC2626' : '#0F9D58')
          .padding(12)
          .width('100%')
          .backgroundColor(
            this.feedbackError
              ? (this.darkMode ? '#3B1818' : '#FEF2F2')
              : (this.darkMode ? '#0F2E1E' : '#ECFDF5')
          )
          .borderRadius(14)
      }

      if (this.loading) {
        Column({ space: 8 }) {
          LoadingProgress().width(28).height(28).color(this.accentColor)
          Text(I18n.t('加载待审核队列…'))
            .fontSize(12.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .width('100%')
        .padding(28)
        .alignItems(HorizontalAlign.Center)
      } else if (this.activeQueue === 'apps') {
        if (this.pendingApps.length === 0) {
          this.EmptyCard(I18n.t('暂无待审核的应用上架申请'))
        } else {
          ForEach(this.pendingApps, (app: QmartAppSummary) => {
            Column({ space: 12 }) {
              Row({ space: 12 }) {
                QmartAppIcon({
                  iconUrl: app.icon_url ?? '',
                  fallbackText: app.name,
                  iconSize: 48,
                  iconRadius: 12
                })
                Column({ space: 3 }) {
                  Row({ space: 6 }) {
                    Text(app.name)
                      .fontSize(15.5)
                      .fontWeight(FontWeight.Bold)
                      .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                      .layoutWeight(1)
                    Text(QmartI18n.tCategory(app.category, this.locale))
                      .fontSize(11)
                      .fontColor(this.accentColor)
                      .padding({ left: 7, right: 7, top: 2, bottom: 2 })
                      .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')
                      .borderRadius(8)
                  }
                  .width('100%')

                  Text(`${app.bundle_name} · ${app.latest_version ? 'v' + app.latest_version : I18n.t('未解析版本')}`)
                    .fontSize(11.5)
                    .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })

                  Text(`${I18n.t('提交者')}：${app.developer_name}${app.github_repo ? ' · ' + app.github_repo : ''}`)
                    .fontSize(11.5)
                    .fontColor(this.darkMode ? '#9CA3AF' : '#475569')
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })
                }
                .layoutWeight(1)
                .alignItems(HorizontalAlign.Start)
              }
              .width('100%')

              if (app.subtitle.length > 0) {
                Text(app.subtitle)
                  .fontSize(12.5)
                  .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                  .maxLines(2)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .width('100%')
              }

              TextInput({
                text: this.getNote(`app_${app.id}`),
                placeholder: I18n.t('审核备注（拒绝时必填，通过时可选）')
              })
                .height(38)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)
                .padding({ left: 12, right: 12 })
                .onChange((val: string) => this.setNote(`app_${app.id}`, val))

              Row({ space: 8 }) {
                Row() {
                  QmartGlassButton({
                    label: I18n.t('通过上架'),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    customTint: '#0F9D58',
                    busy: this.busyId === `app_approve_${app.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleApproveApp(app)
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: I18n.t('拒绝'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    customTint: '#DC2626',
                    busy: this.busyId === `app_reject_${app.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleRejectApp(app)
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: I18n.t('编辑/详情'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.onOpenWizardForApp(app.id)
                  })
                }.layoutWeight(1)
              }
              .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(18)
          }, (app: QmartAppSummary) => `pending-app-${app.id}-${app.status}`)
        }
      } else if (this.activeQueue === 'claims') {
        if (this.pendingClaims.length === 0) {
          this.EmptyCard(I18n.t('暂无待审核的应用认领申请'))
        } else {
          ForEach(this.pendingClaims, (claim: QmartAdminClaimItem) => {
            Column({ space: 10 }) {
              Row({ space: 8 }) {
                Text(claim.app_name)
                  .fontSize(15.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                Text(
                  claim.status === 'pending_admin'
                    ? I18n.t('待人工终审')
                    : (claim.status === 'needs_more_info' ? I18n.t('待补充资料') : I18n.t('待提交验证'))
                )
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(claim.status === 'pending_admin' ? '#D97706' : (claim.status === 'needs_more_info' ? '#7C3AED' : this.accentColor))
                  .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                  .backgroundColor(
                    claim.status === 'pending_admin'
                      ? (this.darkMode ? '#3B2809' : '#FEF3C7')
                      : (claim.status === 'needs_more_info'
                        ? (this.darkMode ? '#2E1A47' : '#F3E8FF')
                        : (this.darkMode ? '#172554' : '#EAF2FF'))
                  )
                  .borderRadius(8)
              }
              .width('100%')

              if (claim.requires_admin_only === true || claim.auto_verified === true || this.hasOfficialConfirmPill(claim)) {
                Row({ space: 6 }) {
                  if (claim.requires_admin_only === true) {
                    Text(I18n.t('仅管理员终审'))
                      .fontSize(10.5)
                      .fontWeight(FontWeight.Medium)
                      .fontColor('#DC2626')
                      .padding({ left: 7, right: 7, top: 2, bottom: 2 })
                      .backgroundColor(this.darkMode ? '#3B1818' : '#FEF2F2')
                      .borderRadius(7)
                  }
                  if (claim.auto_verified === true) {
                    Text(I18n.t('已自动核验'))
                      .fontSize(10.5)
                      .fontWeight(FontWeight.Medium)
                      .fontColor('#0F9D58')
                      .padding({ left: 7, right: 7, top: 2, bottom: 2 })
                      .backgroundColor(this.darkMode ? '#0F2E1E' : '#ECFDF5')
                      .borderRadius(7)
                  }
                  if (this.hasOfficialConfirmPill(claim)) {
                    Text(`${I18n.t('官方确认')}：${claim.official_confirm_status}`)
                      .fontSize(10.5)
                      .fontColor(this.darkMode ? '#9CA3AF' : '#475569')
                  }
                }
                .width('100%')
              }

              Text(`${I18n.t('认领人')}：${claim.claimant_name} (${claim.claimant_email})`)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                .width('100%')

              Text(`${I18n.t('验证方式')}：${this.claimMethodLabel(claim.method)} · ${claim.bundle_name}`)
                .fontSize(12)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                .width('100%')

              if (claim.proof_detail.length > 0 || (claim.proof_url && claim.proof_url.length > 0)) {
                Column({ space: 4 }) {
                  if (claim.proof_detail.length > 0) {
                    Text(`${I18n.t('证明材料')}：${claim.proof_detail}`)
                      .fontSize(12)
                      .fontColor(this.darkMode ? '#E5E7EB' : '#1E293B')
                      .width('100%')
                  }
                  if (claim.proof_url && claim.proof_url.length > 0) {
                    Text(`${I18n.t('凭证链接')}：${claim.proof_url}`)
                      .fontSize(11.5)
                      .fontColor(this.accentColor)
                      .maxLines(2)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                      .width('100%')
                  }
                }
                .padding(10)
                .width('100%')
                .backgroundColor(this.darkMode ? '#26272C' : '#F8FAFC')
                .borderRadius(10)
              }

              TextInput({
                text: this.getNote(`claim_${claim.id}`),
                placeholder: I18n.t('审核备注（可选）')
              })
                .height(38)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)
                .padding({ left: 12, right: 12 })
                .onChange((val: string) => this.setNote(`claim_${claim.id}`, val))

              if (claim.status === 'pending_admin' && claim.requires_admin_only === true && !QmartApi.isAdminUser()) {
                Text(I18n.t('此认领申请涉及敏感权属变更，仅管理员账号可执行批准操作'))
                  .fontSize(11.5)
                  .fontColor('#D97706')
                  .width('100%')
              }

              Row({ space: 8 }) {
                if (claim.status === 'pending_admin' && !(claim.requires_admin_only === true && !QmartApi.isAdminUser())) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('批准认领'),
                      filled: true,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 13,
                      customTint: '#0F9D58',
                      busy: this.busyId === `claim_approve_${claim.id}`,
                      enabledState: this.busyId.length === 0,
                      onTap: () => this.handleApproveClaim(claim)
                    })
                  }.layoutWeight(1)
                }

                Row() {
                  QmartGlassButton({
                    label: I18n.t('驳回'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    customTint: '#DC2626',
                    busy: this.busyId === `claim_reject_${claim.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleRejectClaim(claim)
                  })
                }.layoutWeight(1)

                if (claim.app_slug.length > 0) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('看应用'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 13,
                      onTap: () => this.onOpenAppDetail(claim.app_slug)
                    })
                  }.layoutWeight(1)
                }
              }
              .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(18)
          }, (claim: QmartAdminClaimItem) => `claim-${claim.id}-${claim.status}`)
        }
      } else if (this.activeQueue === 'takedowns') {
        if (this.pendingTakedowns.length === 0) {
          this.EmptyCard(I18n.t('暂无待处理的版权 / DMCA 投诉'))
        } else {
          ForEach(this.pendingTakedowns, (td: QmartAdminTakedownItem) => {
            Column({ space: 10 }) {
              Row({ space: 8 }) {
                Text(`${td.reference_id} · ${td.app_slug || td.report_type}`)
                  .fontSize(15)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .layoutWeight(1)
                Text(this.takedownStatusLabel(td.status))
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(td.status === 'submitted' ? '#DC2626' : '#D97706')
                  .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                  .backgroundColor(
                    td.status === 'submitted'
                      ? (this.darkMode ? '#3B1818' : '#FEF2F2')
                      : (this.darkMode ? '#3B2809' : '#FEF3C7')
                  )
                  .borderRadius(8)
              }
              .width('100%')

              Text(
                `${I18n.t('投诉人')}：${td.reporter_name}${td.reporter_org ? ' (' + td.reporter_org + ')' : ''} · ${td.reporter_email}`
              )
                .fontSize(12)
                .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                .width('100%')

              Text(`${td.report_type} · ${formatQmartDateTime(td.created_at)}`)
                .fontSize(11.5)
                .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                .width('100%')

              if (td.copyrighted_work.length > 0 || td.infringing_url.length > 0 || td.description.length > 0) {
                Column({ space: 4 }) {
                  if (td.copyrighted_work.length > 0) {
                    Text(`${I18n.t('权利作品')}：${td.copyrighted_work}`)
                      .fontSize(12)
                      .fontColor(this.darkMode ? '#E5E7EB' : '#1E293B')
                      .width('100%')
                  }
                  if (td.infringing_url.length > 0) {
                    Text(`${I18n.t('涉诉链接')}：${td.infringing_url}`)
                      .fontSize(11.5)
                      .fontColor(this.accentColor)
                      .maxLines(2)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                      .width('100%')
                  }
                  if (td.description.length > 0) {
                    Text(td.description)
                      .fontSize(12)
                      .lineHeight(17)
                      .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                      .maxLines(4)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                      .width('100%')
                  }
                }
                .padding(10)
                .width('100%')
                .backgroundColor(this.darkMode ? '#26272C' : '#F8FAFC')
                .borderRadius(10)
              }

              TextInput({
                text: this.getNote(`td_${td.id}`),
                placeholder: I18n.t('处理说明（下架或驳回时必填）')
              })
                .height(38)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)
                .padding({ left: 12, right: 12 })
                .onChange((val: string) => this.setNote(`td_${td.id}`, val))

              if (td.status === 'counter_notice') {
                Text(I18n.t('收到反通知后需先重新核查，再执行下架或驳回'))
                  .fontSize(11.5)
                  .fontColor('#D97706')
                  .width('100%')
              }

              Row({ space: 8 }) {
                if (td.status === 'submitted' || td.status === 'counter_notice') {
                  Row() {
                    QmartGlassButton({
                      label: td.status === 'counter_notice' ? I18n.t('重新核查') : I18n.t('标记核查中'),
                      filled: td.status === 'counter_notice',
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      busy: this.busyId === `td_review_${td.id}`,
                      enabledState: this.busyId.length === 0,
                      onTap: () => this.handleResolveTakedown(td, 'under_review')
                    })
                  }.layoutWeight(1)
                }

                if (td.status !== 'counter_notice') {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('确认下架'),
                      filled: true,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      customTint: '#DC2626',
                      busy: this.busyId === `td_down_${td.id}`,
                      enabledState: this.busyId.length === 0,
                      onTap: () => this.handleResolveTakedown(td, 'taken_down')
                    })
                  }.layoutWeight(1)

                  Row() {
                    QmartGlassButton({
                      label: I18n.t('驳回投诉'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      busy: this.busyId === `td_rej_${td.id}`,
                      enabledState: this.busyId.length === 0,
                      onTap: () => this.handleResolveTakedown(td, 'rejected')
                    })
                  }.layoutWeight(1)
                }

                if (td.app_slug.length > 0) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('看应用'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      onTap: () => this.onOpenAppDetail(td.app_slug)
                    })
                  }.layoutWeight(1)
                }
              }
              .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(18)
          }, (td: QmartAdminTakedownItem) => `td-${td.id}-${td.status}`)
        }
      } else if (this.activeQueue === 'moderation') {
        if (this.moderationEvents.length === 0) {
          this.EmptyCard(I18n.t('暂无待复核的安全 / 防投毒告警'))
        } else {
          ForEach(this.moderationEvents, (ev: QmartModerationEventItem) => {
            Column({ space: 10 }) {
              Row({ space: 8 }) {
                Text(ev.app_name || ev.app_slug || `#${ev.id}`)
                  .fontSize(15)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                Text(ev.action)
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor('#DC2626')
                  .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                  .backgroundColor(this.darkMode ? '#3B1818' : '#FEF2F2')
                  .borderRadius(8)
              }
              .width('100%')

              Text(`${ev.category} · ${ev.trigger_source} · ${formatQmartDateTime(ev.created_at)}`)
                .fontSize(11.5)
                .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                .width('100%')

              Text(ev.reason)
                .fontSize(12.5)
                .lineHeight(18)
                .fontColor(this.darkMode ? '#E5E7EB' : '#1E293B')
                .width('100%')

              TextInput({
                text: this.getNote(`mod_${ev.id}`),
                placeholder: I18n.t('复核处理说明（可选）')
              })
                .height(38)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)
                .padding({ left: 12, right: 12 })
                .onChange((val: string) => this.setNote(`mod_${ev.id}`, val))

              Row({ space: 8 }) {
                Row() {
                  QmartGlassButton({
                    label: I18n.t('标记已复核'),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 12.5,
                    busy: this.busyId === `mod_resolve_${ev.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleResolveModeration(ev, false)
                  })
                }.layoutWeight(1)

                if (ev.app_id) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('下架并闭环'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      customTint: '#DC2626',
                      busy: this.busyId === `mod_unpub_${ev.id}`,
                      enabledState: this.busyId.length === 0,
                      onTap: () => this.handleResolveModeration(ev, true)
                    })
                  }.layoutWeight(1)
                }

                if (ev.app_slug.length > 0) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('看应用'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      onTap: () => this.onOpenAppDetail(ev.app_slug)
                    })
                  }.layoutWeight(1)
                }
              }
              .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(18)
          }, (ev: QmartModerationEventItem) => `mod-${ev.id}`)
        }
      } else if (this.activeQueue === 'reviews') {
        if (this.flaggedReviews.length === 0) {
          this.EmptyCard(I18n.t('暂无待处理的异常评论'))
        } else {
          ForEach(this.flaggedReviews, (rev: QmartAdminFlaggedReviewItem) => {
            Column({ space: 10 }) {
              Row({ space: 8 }) {
                Text(rev.app_name)
                  .fontSize(15)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                Text(`★ ${rev.rating}`)
                  .fontSize(12.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor('#D97706')
              }
              .width('100%')

              Text(`${rev.author_name} (${rev.author_email}) · ${I18n.t('可信权重')} ${rev.trust_weight.toFixed(2)}`)
                .fontSize(11.5)
                .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                .width('100%')

              if (rev.title.length > 0) {
                Text(rev.title)
                  .fontSize(13.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .width('100%')
              }
              if (rev.content.length > 0) {
                Text(rev.content)
                  .fontSize(12.5)
                  .lineHeight(18)
                  .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                  .width('100%')
              }

              Row({ space: 8 }) {
                Row() {
                  QmartGlassButton({
                    label: I18n.t('通过（清除异常）'),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 12.5,
                    customTint: '#0F9D58',
                    busy: this.busyId === `rev_approve_${rev.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleModerateReview(rev, false)
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: I18n.t('隐藏评论'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 12.5,
                    customTint: '#DC2626',
                    busy: this.busyId === `rev_hide_${rev.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleModerateReview(rev, true)
                  })
                }.layoutWeight(1)

                if (rev.app_slug.length > 0) {
                  Row() {
                    QmartGlassButton({
                      label: I18n.t('看应用'),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 36,
                      fontSize: 12.5,
                      onTap: () => this.onOpenAppDetail(rev.app_slug)
                    })
                  }.layoutWeight(1)
                }
              }
              .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(18)
          }, (rev: QmartAdminFlaggedReviewItem) => `flagged-rev-${rev.id}`)
        }
      } else {
        if (this.historyItems.length === 0) {
          this.EmptyCard(I18n.t('暂无审核历史记录'))
        } else {
          ForEach(this.historyItems, (item: QmartReviewHistoryItem) => {
            Column({ space: 6 }) {
              Row({ space: 8 }) {
                Text(item.app_name || (item.app_slug ?? '') || `#${item.id}`)
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                Text(this.historyOutcomeLabel(item.outcome))
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.historyOutcomeColor(item.outcome))
              }
              .width('100%')

              Text(`${item.actor_name} (${item.actor_role}) · ${formatQmartDateTime(item.created_at)}`)
                .fontSize(11.5)
                .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                .width('100%')

              if (item.reason.length > 0) {
                Text(item.reason)
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#CBD5E1' : '#475569')
                  .maxLines(2)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .width('100%')
              }
            }
            .width('100%')
            .padding(14)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(16)
            .onClick(() => {
              const slug = (item.app_slug ?? '').trim();
              if (slug.length > 0) {
                this.onOpenAppDetail(slug);
              }
            })
          }, (item: QmartReviewHistoryItem) => `hist-${item.id}`)
        }
      }
    }
    .width('100%')
  }

  @Builder
  private EmptyCard(text: string) {
    Column({ space: 6 }) {
      SymbolGlyph($r('sys.symbol.checkmark_circle'))
        .fontSize(26)
        .fontColor(['#0F9D58'])
      Text(text)
        .fontSize(13.5)
        .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
    }
    .width('100%')
    .padding(28)
    .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
    .borderRadius(18)
    .alignItems(HorizontalAlign.Center)
  }
}
