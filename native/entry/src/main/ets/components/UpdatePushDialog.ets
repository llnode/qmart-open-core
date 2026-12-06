import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { deviceInfo, pasteboard } from '@kit.BasicServicesKit';
import {
  QmartApi,
  QmartMeowChallengeResponse,
  QmartPushStatus,
  QmartPushSubscribePayload
} from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { QmartUpdateService } from '../data/QmartUpdateService';
import { Palette } from '../theme/Palette';
import { StoreLayout } from '../theme/StoreDesign';
import { QmartGlassButton } from './QmartGlassButton';

@Component
export struct UpdatePushDialog {
  onClose: () => void = () => {};
  @StorageProp('darkMode') private darkMode: boolean = false;
  @StorageProp('windowHeight') private windowHeight: number = 0;
  @StorageProp('qmartLocale') private locale: string = 'zh-Hans';
  @StorageProp('qmartAccent') private accentColor: string = QMART_DEFAULT_ACCENT;

  @State private loading: boolean = true;
  @State private busy: boolean = false;
  @State private pushStatus: QmartPushStatus | undefined = undefined;
  @State private vapidKey: string = '';
  @State private meowNickname: string = '';
  @State private meowCode: string = '';
  @State private meowPendingTarget: string = '';
  @State private endpoint: string = '';
  @State private p256dh: string = '';
  @State private authKey: string = '';
  @State private enabledSwitch: boolean = true;
  @State private statusMsg: string = '';

  private clientId: string = '';
  private disposed: boolean = false;

  private colors(): Palette {
    return Palette.forMode(this.darkMode);
  }

  private ctx(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  private isZh(): boolean {
    return this.locale.startsWith('zh');
  }

  private isMeowBound(): boolean {
    return Boolean(this.pushStatus?.configured && this.pushStatus.channel === 'meow' && this.pushStatus.meow_verified);
  }

  aboutToAppear(): void {
    this.disposed = false;
    this.loadState();
  }

  aboutToDisappear(): void {
    this.disposed = true;
  }

  private async loadState(): Promise<void> {
    this.loading = true;
    this.statusMsg = '';
    try {
      this.clientId = await QmartUpdateService.getOrCreateClientId(this.ctx());
      const vapid = await QmartApi.getPushVapidPublicKey();
      const st = await QmartApi.getPushStatus(this.clientId);
      if (this.disposed) {
        return;
      }
      this.vapidKey = vapid.public_key || '';
      this.pushStatus = st;
      this.enabledSwitch = st.configured ? st.enabled : true;
      if (st.meow_nickname && st.meow_nickname.length > 0) {
        this.meowNickname = st.meow_nickname;
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = QmartI18n.tf('push_connect_failed', { 'err': String(err) }, this.locale);
      }
    } finally {
      if (!this.disposed) {
        this.loading = false;
      }
    }
  }

  private async copyVapid(): Promise<void> {
    if (!this.vapidKey) {
      return;
    }
    try {
      await pasteboard.getSystemPasteboard().setData(
        pasteboard.createData(pasteboard.MIMETYPE_TEXT_PLAIN, this.vapidKey)
      );
      promptAction.showToast({ message: QmartI18n.t('push_vapid_copied', this.locale) });
    } catch (_) {
      this.statusMsg = QmartI18n.t('push_copy_failed', this.locale);
    }
  }

  private async sendMeowChallenge(): Promise<void> {
    if (this.busy) {
      return;
    }
    const clean = this.meowNickname.trim();
    if (clean.length === 0) {
      this.statusMsg = this.isZh() ? '请输入你的 MeoW 昵称' : 'Enter your MeoW nickname';
      return;
    }
    this.busy = true;
    this.statusMsg = '';
    try {
      const deviceName = deviceInfo.marketName || deviceInfo.productModel || 'HarmonyOS';
      const res: QmartMeowChallengeResponse = await QmartApi.requestMeowChallenge(this.clientId, clean, deviceName);
      if (!this.disposed) {
        this.meowPendingTarget = res.nickname || clean;
        this.meowCode = '';
        this.statusMsg = this.isZh()
          ? '验证码已发送到 MeoW，10 分钟内有效'
          : 'Verification code sent to MeoW, valid for 10 minutes';
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = String(err);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private async confirmMeowChallenge(): Promise<void> {
    if (this.busy) {
      return;
    }
    const code = this.meowCode.trim();
    if (code.length < 6) {
      this.statusMsg = this.isZh() ? '请输入 6 位验证码' : 'Enter the 6-digit code';
      return;
    }
    this.busy = true;
    this.statusMsg = '';
    try {
      const deviceName = deviceInfo.marketName || deviceInfo.productModel || 'HarmonyOS';
      const st: QmartPushStatus = await QmartApi.confirmMeowChallenge(
        this.clientId,
        code,
        deviceName,
        this.enabledSwitch
      );
      if (!this.disposed) {
        this.pushStatus = st;
        this.meowPendingTarget = '';
        this.meowCode = '';
        this.statusMsg = this.isZh()
          ? `MeoW 推送已开启（${st.meow_nickname ?? this.meowNickname.trim()}），正在同步本机应用清单…`
          : `MeoW push enabled (${st.meow_nickname ?? this.meowNickname.trim()}); syncing installed apps…`;
      }
      await QmartUpdateService.syncAndCheckInstalledUpdates(this.ctx(), false, true);
      if (!this.disposed) {
        this.pushStatus = await QmartApi.getPushStatus(this.clientId);
        this.statusMsg = this.isZh()
          ? `MeoW 更新推送已开启（${this.pushStatus.meow_nickname ?? ''}）`
          : `MeoW update push enabled (${this.pushStatus.meow_nickname ?? ''})`;
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = String(err);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private async applyEnabledToggle(nextEnabled: boolean): Promise<void> {
    this.enabledSwitch = nextEnabled;
    if (!this.pushStatus?.configured || this.busy) {
      return;
    }
    const ch = this.pushStatus.channel;
    if (ch !== 'meow' && ch !== 'native') {
      return;
    }
    this.busy = true;
    try {
      const deviceName = deviceInfo.marketName || deviceInfo.productModel || 'HarmonyOS';
      const subPayload: QmartPushSubscribePayload = {
        client_id: this.clientId,
        channel: ch,
        meow_nickname: ch === 'meow' ? this.pushStatus.meow_nickname : undefined,
        device_name: deviceName,
        enabled: nextEnabled
      };
      const st = await QmartApi.subscribePush(subPayload);
      if (!this.disposed) {
        this.pushStatus = st;
        this.statusMsg = nextEnabled
          ? (this.isZh() ? '已开启更新推送提醒' : 'Update push enabled')
          : (this.isZh() ? '已暂停更新推送提醒' : 'Update push paused');
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = String(err);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private async saveSubscription(mode: string): Promise<void> {
    if (this.busy) {
      return;
    }
    if (mode === 'webpush' && (!this.endpoint.trim() || !this.p256dh.trim() || !this.authKey.trim())) {
      this.statusMsg = QmartI18n.t('push_fill_required', this.locale);
      return;
    }
    this.busy = true;
    this.statusMsg = '';
    try {
      const deviceName = deviceInfo.marketName || deviceInfo.productModel || 'HarmonyOS';
      const subPayload: QmartPushSubscribePayload = {
        client_id: this.clientId,
        channel: mode,
        endpoint: mode === 'webpush' ? this.endpoint.trim() : undefined,
        p256dh: mode === 'webpush' ? this.p256dh.trim() : undefined,
        auth: mode === 'webpush' ? this.authKey.trim() : undefined,
        device_name: deviceName,
        enabled: this.enabledSwitch
      };
      const st: QmartPushStatus = await QmartApi.subscribePush(subPayload);
      if (!this.disposed) {
        this.pushStatus = st;
        this.statusMsg = mode === 'webpush'
          ? QmartI18n.t('push_webpush_saved', this.locale)
          : QmartI18n.t('push_native_saved', this.locale);
      }
      await QmartUpdateService.syncAndCheckInstalledUpdates(this.ctx(), false, true);
      if (!this.disposed) {
        this.pushStatus = await QmartApi.getPushStatus(this.clientId);
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = QmartI18n.tf('push_save_failed', { 'err': String(err) }, this.locale);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private async sendTestPush(): Promise<void> {
    if (this.busy) {
      return;
    }
    this.busy = true;
    this.statusMsg = '';
    try {
      await QmartApi.sendTestPush(this.clientId);
      if (!this.disposed) {
        this.statusMsg = this.isMeowBound()
          ? (this.isZh() ? '测试通知已发送，请查看 MeoW' : 'Test notification sent. Check MeoW.')
          : QmartI18n.t('push_test_sent', this.locale);
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = QmartI18n.tf('push_test_failed', { 'err': String(err) }, this.locale);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private async removeSubscription(): Promise<void> {
    if (this.busy) {
      return;
    }
    this.busy = true;
    this.statusMsg = '';
    try {
      await QmartApi.unsubscribePush(this.clientId);
      if (!this.disposed) {
        this.pushStatus = {
          configured: false,
          client_id: this.clientId,
          channel: '',
          enabled: false,
          endpoint_host: '',
          meow_nickname: '',
          meow_verified: false,
          watched_count: 0
        };
        this.meowPendingTarget = '';
        this.meowCode = '';
        this.statusMsg = QmartI18n.t('push_unsubscribed', this.locale);
      }
    } catch (err) {
      if (!this.disposed) {
        this.statusMsg = String(err);
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  private statusChannelSuffix(): string {
    if (!this.pushStatus?.configured) {
      return '';
    }
    if (this.pushStatus.channel === 'meow' && this.pushStatus.meow_nickname) {
      return ` · MeoW (${this.pushStatus.meow_nickname})`;
    }
    if (this.pushStatus.endpoint_host) {
      return ` · ${this.pushStatus.endpoint_host}`;
    }
    return '';
  }

  build() {
    Stack({ alignContent: Alignment.Center }) {
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(this.colors().scrim)
        .onClick(() => this.onClose())

      Column({ space: 0 }) {
        Row({ space: 12 }) {
          Text(QmartI18n.t('updates_push', this.locale))
            .fontSize(19)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 34,
            buttonHeight: 34,
            iconSize: 16,
            onTap: () => this.onClose()
          })
        }
        .width('100%')
        .padding({ left: 20, right: 16, top: 16, bottom: 10 })

        Scroll() {
          Column({ space: 14 }) {
            if (this.loading) {
              Row() {
                LoadingProgress().width(28).height(28).color(this.accentColor)
              }
              .width('100%')
              .padding({ top: 24, bottom: 24 })
              .justifyContent(FlexAlign.Center)
            } else {
              // Status overview banner
              Column({ space: 6 }) {
                Row() {
                  Text(this.pushStatus?.configured
                    ? QmartI18n.t('push_connected_title', this.locale)
                    : QmartI18n.t('push_not_subscribed_title', this.locale))
                    .fontSize(15)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.colors().text)
                    .layoutWeight(1)
                  Toggle({ type: ToggleType.Switch, isOn: this.enabledSwitch })
                    .selectedColor(this.accentColor)
                    .onChange((v: boolean) => {
                      if (v !== this.enabledSwitch) {
                        this.applyEnabledToggle(v);
                      }
                    })
                }
                .width('100%')

                Text(
                  QmartI18n.tf('push_status_meta', { 'count': String(this.pushStatus?.watched_count ?? 0) }, this.locale) +
                    this.statusChannelSuffix()
                )
                  .fontSize(12)
                  .fontColor(this.colors().textSecondary)
                  .width('100%')
              }
              .width('100%')
              .padding(14)
              .backgroundColor(this.colors().fill)
              .borderRadius(16)

              // MeoW HarmonyOS Native Push Section (Recommended)
              Column({ space: 10 }) {
                Row({ space: 8 }) {
                  Text(this.isZh() ? 'MeoW 推送（鸿蒙推荐）' : 'MeoW Push (Recommended)')
                    .fontSize(14.5)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.colors().text)
                    .layoutWeight(1)
                  if (this.isMeowBound()) {
                    Text(this.isZh() ? '已绑定' : 'Linked')
                      .fontSize(11)
                      .fontWeight(FontWeight.Medium)
                      .fontColor('#16A34A')
                      .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                      .backgroundColor(this.darkMode ? '#143322' : '#DCFCE7')
                      .borderRadius(999)
                  }
                }
                .width('100%')

                Text(this.isZh()
                  ? '输入 MeoW 昵称并验证 6 位验证码后，已安装应用发布新版本时将通过 MeoW 即时提醒。'
                  : 'Verify your MeoW nickname with a 6-digit code to receive instant HarmonyOS update notifications.')
                  .fontSize(12)
                  .lineHeight(17)
                  .fontColor(this.colors().textSecondary)
                  .width('100%')

                Row({ space: 8 }) {
                  TextInput({
                    text: this.meowNickname,
                    placeholder: this.isZh() ? '输入你的 MeoW 昵称' : 'Enter your MeoW nickname'
                  })
                    .layoutWeight(1)
                    .height(42)
                    .fontSize(13.5)
                    .fontColor(this.colors().text)
                    .backgroundColor(this.colors().fill)
                    .borderRadius(12)
                    .padding({ left: 12, right: 12 })
                    .onChange((v: string) => {
                      this.meowNickname = v;
                    })

                  QmartGlassButton({
                    label: this.meowPendingTarget.length > 0
                      ? (this.isZh() ? '重发' : 'Resend')
                      : (this.isZh() ? '发送验证码' : 'Send Code'),
                    filled: true,
                    buttonHeight: 42,
                    fontSize: 12.5,
                    busy: this.busy,
                    enabledState: !this.busy,
                    onTap: () => this.sendMeowChallenge()
                  })
                }
                .width('100%')

                if (this.meowPendingTarget.length > 0) {
                  Row({ space: 8 }) {
                    TextInput({
                      text: this.meowCode,
                      placeholder: this.isZh() ? '输入 6 位验证码' : 'Enter 6-digit code'
                    })
                      .type(InputType.Number)
                      .maxLength(6)
                      .layoutWeight(1)
                      .height(42)
                      .fontSize(14)
                      .fontColor(this.colors().text)
                      .backgroundColor(this.colors().fill)
                      .borderRadius(12)
                      .padding({ left: 12, right: 12 })
                      .onChange((v: string) => {
                        this.meowCode = v;
                      })

                    QmartGlassButton({
                      label: this.isZh() ? '验证并开启' : 'Verify & Enable',
                      filled: true,
                      buttonHeight: 42,
                      fontSize: 12.5,
                      busy: this.busy,
                      enabledState: !this.busy,
                      onTap: () => this.confirmMeowChallenge()
                    })
                  }
                  .width('100%')
                }

                if (this.isMeowBound()) {
                  QmartGlassButton({
                    label: this.isZh() ? '发送 MeoW 测试通知' : 'Send MeoW Test',
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 38,
                    fontSize: 13,
                    customTint: this.accentColor,
                    enabledState: !this.busy,
                    onTap: () => this.sendTestPush()
                  })
                }
              }
              .width('100%')

              Divider().strokeWidth(0.5).color(this.colors().border)

              // Native local update sync & badge activation (1-tap!)
              QmartGlassButton({
                label: QmartI18n.t('push_enable_native_btn', this.locale),
                symbol: $r('sys.symbol.bell_fill'),
                filled: false,
                fillWidth: true,
                buttonHeight: 40,
                fontSize: 13,
                customTint: this.accentColor,
                busy: this.busy,
                enabledState: !this.busy,
                onTap: () => this.saveSubscription('native')
              })

              Divider().strokeWidth(0.5).color(this.colors().border)

              // WebPush RFC 8291 VAPID advanced configuration
              Row({ space: 8 }) {
                Text(QmartI18n.t('push_webpush_section', this.locale))
                  .fontSize(14)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.colors().text)
                  .layoutWeight(1)
                QmartGlassButton({
                  label: QmartI18n.t('push_copy_vapid_btn', this.locale),
                  filled: false,
                  buttonHeight: 32,
                  fontSize: 12,
                  customTint: this.accentColor,
                  enabledState: this.vapidKey.length > 0,
                  onTap: () => this.copyVapid()
                })
              }
              .width('100%')

              TextInput({ text: this.endpoint, placeholder: 'Endpoint · https://…' })
                .width('100%')
                .height(44)
                .fontSize(13)
                .fontColor(this.colors().text)
                .backgroundColor(this.colors().fill)
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.endpoint = v;
                })

              TextInput({ text: this.p256dh, placeholder: QmartI18n.t('push_p256dh_placeholder', this.locale) })
                .width('100%')
                .height(44)
                .fontSize(13)
                .fontColor(this.colors().text)
                .backgroundColor(this.colors().fill)
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.p256dh = v;
                })

              TextInput({ text: this.authKey, placeholder: QmartI18n.t('push_auth_placeholder', this.locale) })
                .width('100%')
                .height(44)
                .fontSize(13)
                .fontColor(this.colors().text)
                .backgroundColor(this.colors().fill)
                .borderRadius(12)
                .padding({ left: 12, right: 12 })
                .onChange((v: string) => {
                  this.authKey = v;
                })

              Row({ space: 10 }) {
                Row() {
                  QmartGlassButton({
                    label: QmartI18n.t('push_save_btn', this.locale),
                    filled: true,
                    fillWidth: true,
                    buttonHeight: 40,
                    fontSize: 13,
                    busy: this.busy,
                    enabledState: !this.busy,
                    onTap: () => this.saveSubscription('webpush')
                  })
                }.layoutWeight(1)

                if (this.pushStatus?.configured && this.pushStatus.channel === 'webpush') {
                  Row() {
                    QmartGlassButton({
                      label: QmartI18n.t('push_send_test_btn', this.locale),
                      filled: false,
                      fillWidth: true,
                      buttonHeight: 40,
                      fontSize: 13,
                      customTint: this.accentColor,
                      enabledState: !this.busy,
                      onTap: () => this.sendTestPush()
                    })
                  }.layoutWeight(1)
                }
              }
              .width('100%')

              if (this.pushStatus?.configured) {
                QmartGlassButton({
                  label: QmartI18n.t('push_unsubscribe_btn', this.locale),
                  filled: false,
                  fillWidth: true,
                  buttonHeight: 38,
                  fontSize: 13,
                  customTint: '#D93025',
                  enabledState: !this.busy,
                  onTap: () => this.removeSubscription()
                })
              }
            }

            if (this.statusMsg.length > 0) {
              Text(this.statusMsg)
                .fontSize(12.5)
                .lineHeight(18)
                .fontColor(this.colors().textSecondary)
                .width('100%')
            }
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)
          .padding({ left: 20, right: 20, bottom: 20 })
        }
        .width('100%')
        .constraintSize({ maxHeight: Math.min(580, StoreLayout.sheetMaxHeight(this.windowHeight)) })
        .scrollBar(BarState.Off)
      }
      .width('calc(100% - 36vp)')
      .constraintSize({ maxWidth: StoreLayout.sheetWidth })
      .backgroundColor(this.colors().surface)
      .borderRadius(StoreLayout.dialogRadius)
      .clip(true)
    }
    .width('100%')
    .height('100%')
    .position({ x: 0, y: 0 })
  }
}
