import { promptAction } from '@kit.ArkUI';
import {
  formatQmartDateTime,
  QmartAdminClaimItem,
  QmartAdminFlaggedReviewItem,
  QmartApi,
  QmartAppSummary,
  QmartModerationEventItem,
  QmartReviewHistoryItem,
  QmartReviewQueuesSummary
} from '../data/QmartApi';
import { I18n } from '../data/I18n';
import { QmartI18n } from '../data/QmartI18n';
import { QmartAppIcon } from './ExploreComponents';
import { QmartGlassButton } from './QmartGlassButton';

@Component
export struct StaffReviewHub {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('accentColor') accentColor: string = '#0A59F7';
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';

  @Prop @Watch('onRefreshTriggerChanged') refreshTrigger: number = 0;
  onOpenAppDetail: (slug: string) => void = () => {};
  onOpenWizardForApp: (appId: number) => void = () => {};

  private onRefreshTriggerChanged(): void {
    this.loadAllQueues();
  }

  @State activeQueue: string = 'apps'; // 'apps' | 'claims' | 'moderation' | 'reviews' | 'history'
  @State loading: boolean = false;
  @State busyId: string = '';
  @State feedbackText: string = '';
  @State feedbackError: boolean = false;

  @State summary: QmartReviewQueuesSummary = {
    pending_apps_count: 0,
    pending_claims_count: 0,
    pending_moderation_count: 0,
    pending_reviews_count: 0,
    total_pending_count: 0
  };
  @State pendingApps: QmartAppSummary[] = [];
  @State pendingClaims: QmartAdminClaimItem[] = [];
  @State moderationEvents: QmartModerationEventItem[] = [];
  @State flaggedReviews: QmartAdminFlaggedReviewItem[] = [];
  @State historyItems: QmartReviewHistoryItem[] = [];

  @State noteDrafts: Record<string, string> = {};

  aboutToAppear(): void {
    this.loadAllQueues();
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
    if (this.loading) {
      return;
    }
    this.loading = true;
    try {
      const sum = await QmartApi.getStaffQueuesSummary();
      this.summary = sum;
      await this.loadActiveQueueData();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.loading = false;
    }
  }

  private async loadActiveQueueData(): Promise<void> {
    if (this.activeQueue === 'apps') {
      this.pendingApps = await QmartApi.listAdminApps('pending_review');
    } else if (this.activeQueue === 'claims') {
      const allClaims = await QmartApi.listAdminClaims();
      this.pendingClaims = allClaims.filter((c: QmartAdminClaimItem) =>
        c.status === 'pending_admin' || c.status === 'pending_proof'
      );
    } else if (this.activeQueue === 'moderation') {
      this.moderationEvents = await QmartApi.listModerationEvents(true);
    } else if (this.activeQueue === 'reviews') {
      this.flaggedReviews = await QmartApi.listFlaggedReviews(true);
    } else if (this.activeQueue === 'history') {
      const hist = await QmartApi.getReviewHistory('all');
      this.historyItems = hist.items;
    }
  }

  private async switchQueue(queueKey: string): Promise<void> {
    this.activeQueue = queueKey;
    this.feedbackText = '';
    this.loading = true;
    try {
      await this.loadActiveQueueData();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.loading = false;
    }
  }

  private async handleApproveApp(app: QmartAppSummary): Promise<void> {
    const key = `app_${app.id}`;
    this.busyId = key;
    try {
      await QmartApi.publishAppAsStaff(app.id, this.getNote(key));
      this.notify(`${I18n.t('已审核通过并上架')}「${app.name}」`);
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
  }

  private async handleRejectApp(app: QmartAppSummary): Promise<void> {
    const key = `app_${app.id}`;
    const note = this.getNote(key).trim();
    if (note.length < 2) {
      this.notify(I18n.t('请先填写至少 2 个字的拒绝原因'), true);
      return;
    }
    this.busyId = key;
    try {
      await QmartApi.rejectAppAsStaff(app.id, note);
      this.notify(`${I18n.t('已拒绝应用')}「${app.name}」`);
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
  }

  private async handleApproveClaim(claim: QmartAdminClaimItem): Promise<void> {
    const key = `claim_${claim.id}`;
    this.busyId = key;
    try {
      await QmartApi.approveClaimAsStaff(claim.id, this.getNote(key));
      this.notify(`${I18n.t('已批准认领')}「${claim.app_name}」`);
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
  }

  private async handleRejectClaim(claim: QmartAdminClaimItem): Promise<void> {
    const key = `claim_${claim.id}`;
    const note = this.getNote(key).trim();
    this.busyId = key;
    try {
      await QmartApi.rejectClaimAsStaff(claim.id, note || I18n.t('认领凭证核验未通过'));
      this.notify(`${I18n.t('已驳回认领申请')}「${claim.app_name}」`);
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
  }

  private async handleResolveModeration(ev: QmartModerationEventItem, alsoUnpublish: boolean): Promise<void> {
    const key = `mod_${ev.id}`;
    const note = this.getNote(key).trim();
    this.busyId = key;
    try {
      if (alsoUnpublish && ev.app_id) {
        await QmartApi.unpublishAppAsStaff(ev.app_id, note || ev.reason);
      }
      await QmartApi.resolveModerationEvent(
        ev.id,
        note || (alsoUnpublish ? I18n.t('已下架并闭环处理') : I18n.t('人工复核确认安全'))
      );
      this.notify(alsoUnpublish ? I18n.t('已下架应用并关闭安全告警') : I18n.t('安全告警已标记复核'));
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
  }

  private async handleModerateReview(rev: QmartAdminFlaggedReviewItem, hide: boolean): Promise<void> {
    const key = `rev_${rev.id}`;
    const note = this.getNote(key).trim();
    this.busyId = key;
    try {
      if (hide) {
        await QmartApi.hideFlaggedReview(rev.id, note);
        this.notify(I18n.t('已隐藏该异常评论并重算评分'));
      } else {
        await QmartApi.approveFlaggedReview(rev.id, note);
        this.notify(I18n.t('已通过评论并清除异常标记'));
      }
      await this.loadAllQueues();
    } catch (err) {
      this.notify(String(err), true);
    } finally {
      this.busyId = '';
    }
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
      return I18n.t('证书签验');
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
                    busy: this.busyId === `app_${app.id}`,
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
                Text(claim.status === 'pending_admin' ? I18n.t('待人工终审') : I18n.t('待提交验证'))
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(claim.status === 'pending_admin' ? '#D97706' : '#0A59F7')
                  .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                  .backgroundColor(
                    claim.status === 'pending_admin'
                      ? (this.darkMode ? '#3B2809' : '#FEF3C7')
                      : (this.darkMode ? '#172554' : '#EAF2FF')
                  )
                  .borderRadius(8)
              }
              .width('100%')

              Text(`${I18n.t('认领人')}：${claim.claimant_name} (${claim.claimant_email})`)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                .width('100%')

              Text(`${I18n.t('验证方式')}：${this.claimMethodLabel(claim.method)} · ${claim.bundle_name}`)
                .fontSize(12)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                .width('100%')

              if (claim.proof_detail.length > 0) {
                Text(`${I18n.t('证明材料')}：${claim.proof_detail}`)
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#E5E7EB' : '#1E293B')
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

              Row({ space: 8 }) {
                Row() {
                  QmartGlassButton({
                    label: I18n.t('批准认领'),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    customTint: '#0F9D58',
                    busy: this.busyId === `claim_${claim.id}`,
                    enabledState: this.busyId.length === 0,
                    onTap: () => this.handleApproveClaim(claim)
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: I18n.t('驳回'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 36,
                    fontSize: 13,
                    customTint: '#DC2626',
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
                    busy: this.busyId === `mod_${ev.id}`,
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
                    busy: this.busyId === `rev_${rev.id}`,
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
                Text(item.app_name || item.app_slug)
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
              if (item.app_slug.length > 0) {
                this.onOpenAppDetail(item.app_slug);
              }
            })
          }, (item: QmartReviewHistoryItem) => `hist-${item.event_id}`)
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
