import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';

export const QMART_SPLIT_MIN_WIDTH: number = 256;
export const QMART_SPLIT_MAX_WIDTH: number = 440;
export const QMART_SPLIT_DEFAULT_WIDTH: number = 332;

function clampSplitWidth(value: number, minWidth: number, maxWidth: number): number {
  if (!Number.isFinite(value)) {
    return minWidth;
  }
  return Math.round(Math.min(maxWidth, Math.max(minWidth, value)));
}

@Component
struct QmartSplitDivider {
  @StorageProp('darkMode') private darkMode: boolean = false;
  @Prop accentColor: string = QMART_DEFAULT_ACCENT;
  onResizeStart: () => void = () => {};
  onResize: (offset: number) => void = () => {};
  onResizeEnd: () => void = () => {};
  onResetDefault: () => void = () => {};
  @State private dragging: boolean = false;
  @State private hovered: boolean = false;

  build() {
    Stack({ alignContent: Alignment.Center }) {
      Column() {}
        .width(this.dragging ? 2 : 0.8)
        .height('100%')
        .backgroundColor(
          this.dragging
            ? this.accentColor
            : (this.darkMode ? '#27272D' : '#E2E6ED')
        )

      Stack({ alignContent: Alignment.Center }) {
        Column() {}
          .width(2)
          .height(22)
          .borderRadius(1)
          .backgroundColor(
            this.dragging
              ? Color.White
              : (this.darkMode ? '#6B7280' : '#94A3B8')
          )
      }
      .width(12)
      .height(42)
      .borderRadius(6)
      .backgroundColor(
        this.dragging
          ? this.accentColor
          : (this.hovered
            ? (this.darkMode ? '#32353D' : '#DCE2EC')
            : (this.darkMode ? '#1F2127' : '#EAEEF4'))
      )
    }
    .width(24)
    .height('100%')
    .backgroundColor(Color.Transparent)
    .onHover((isHover: boolean) => {
      this.hovered = isHover;
    })
    .gesture(
      GestureGroup(
        GestureMode.Exclusive,
        PanGesture({ direction: PanDirection.Horizontal, distance: 1 })
          .onActionStart(() => {
            this.dragging = true;
            this.onResizeStart();
          })
          .onActionUpdate((event: GestureEvent) => {
            this.onResize(event.offsetX);
          })
          .onActionEnd(() => {
            this.dragging = false;
            this.onResizeEnd();
          })
          .onActionCancel(() => {
            this.dragging = false;
            this.onResizeEnd();
          }),
        TapGesture({ count: 2 })
          .onAction(() => {
            this.onResetDefault();
          })
      )
    )
  }
}

/**
 * Qilo-style resizable 2-pane split workspace for Tablet / Foldable / PC wide mode.
 * Left pane stays mounted as L1 navigation; right pane hosts L2/L3/L4/L5 drill-down.
 */
@Component
export struct QmartResizableSplit {
  @Prop rightSide: boolean = false;
  @Prop @Watch('applyInitialWidth') initialWidth: number = QMART_SPLIT_DEFAULT_WIDTH;
  @Prop minWidth: number = QMART_SPLIT_MIN_WIDTH;
  @Prop maxWidth: number = QMART_SPLIT_MAX_WIDTH;
  @Prop defaultWidth: number = QMART_SPLIT_DEFAULT_WIDTH;
  @Prop accentColor: string = QMART_DEFAULT_ACCENT;
  onWidthSettled: (width: number) => void = () => {};
  @BuilderParam sidebarContent: () => void = this.emptySlot;
  @BuilderParam detailContent: () => void = this.emptySlot;

  @State private sideWidth: number = QMART_SPLIT_DEFAULT_WIDTH;
  @State private availableWidth: number = 800;
  private dragStartWidth: number = QMART_SPLIT_DEFAULT_WIDTH;
  private alive: boolean = false;

  @Builder
  private emptySlot() {}

  aboutToAppear(): void {
    this.alive = true;
    this.applyInitialWidth();
  }

  aboutToDisappear(): void {
    this.alive = false;
  }

  private applyInitialWidth(): void {
    const next = clampSplitWidth(this.initialWidth, this.minWidth, this.maxWidth);
    if (Math.abs(next - this.sideWidth) > 0.5) {
      this.sideWidth = next;
    }
  }

  private effectiveMinWidth(): number {
    if (this.availableWidth > 0 && this.availableWidth < 740) {
      return Math.min(this.minWidth, Math.floor(this.availableWidth * 0.40));
    }
    return this.minWidth;
  }

  private effectiveMaxWidth(): number {
    const minDetail = this.availableWidth > 0 && this.availableWidth < 760 ? 320 : 380;
    if (this.availableWidth <= 0) {
      return Math.max(this.effectiveMinWidth(), this.maxWidth);
    }
    return Math.max(
      this.effectiveMinWidth(),
      Math.min(this.maxWidth, Math.floor(this.availableWidth - minDetail))
    );
  }

  private clampedSideWidth(): number {
    return clampSplitWidth(this.sideWidth, this.effectiveMinWidth(), this.effectiveMaxWidth());
  }

  private dragWidth(offset: number): void {
    const raw = this.dragStartWidth + offset * (this.rightSide ? -1 : 1);
    this.sideWidth = clampSplitWidth(raw, this.effectiveMinWidth(), this.effectiveMaxWidth());
  }

  private finishDrag(): void {
    const settled = this.clampedSideWidth();
    this.sideWidth = settled;
    if (this.alive) {
      this.onWidthSettled(settled);
    }
  }

  private resetWidth(): void {
    const next = clampSplitWidth(this.defaultWidth, this.effectiveMinWidth(), this.effectiveMaxWidth());
    this.sideWidth = next;
    if (this.alive) {
      this.onWidthSettled(next);
    }
  }

  build() {
    Stack() {
      Row() {
        Column() {
          this.sidebarContent()
        }
        .width(this.clampedSideWidth())
        .height('100%')
        .clip(true)
        .direction(this.rightSide ? Direction.Rtl : Direction.Ltr)

        Column() {
          this.detailContent()
        }
        .layoutWeight(1)
        .height('100%')
        .clip(true)
        .direction(this.rightSide ? Direction.Rtl : Direction.Ltr)
      }
      .width('100%')
      .height('100%')
      .direction(this.rightSide ? Direction.Rtl : Direction.Ltr)

      QmartSplitDivider({
        accentColor: this.accentColor,
        onResizeStart: () => {
          this.dragStartWidth = this.clampedSideWidth();
        },
        onResize: (offset: number) => this.dragWidth(offset),
        onResizeEnd: () => this.finishDrag(),
        onResetDefault: () => this.resetWidth()
      })
        .position({
          x: this.rightSide
            ? Math.max(0, this.availableWidth - this.clampedSideWidth() - 12)
            : Math.max(0, this.clampedSideWidth() - 12),
          y: 0
        })
    }
    .width('100%')
    .height('100%')
    .direction(Direction.Ltr)
    .onAreaChange((_old: Area, area: Area) => {
      const w = Number(area.width);
      if (Number.isFinite(w) && w > 0 && Math.abs(w - this.availableWidth) > 0.5) {
        this.availableWidth = w;
      }
    })
  }
}
