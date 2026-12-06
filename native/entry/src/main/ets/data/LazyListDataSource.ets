/**
 * Lightweight HarmonyOS LazyForEach DataSource for virtualized Lists (Explore, Search, Ranking).
 * Only visible rows + cachedCount are inflated into the ArkUI render tree.
 */
export class LazyListDataSource<T> implements IDataSource {
  private items: T[] = [];
  private listeners: DataChangeListener[] = [];

  constructor(initial?: T[]) {
    if (initial && initial.length > 0) {
      this.items = initial.slice();
    }
  }

  totalCount(): number {
    return this.items.length;
  }

  getData(index: number): T {
    return this.items[index];
  }

  setItems(next: T[]): void {
    this.items = next.slice();
    for (let i = 0; i < this.listeners.length; i++) {
      this.listeners[i].onDataReloaded();
    }
  }

  registerDataChangeListener(listener: DataChangeListener): void {
    if (this.listeners.indexOf(listener) < 0) {
      this.listeners.push(listener);
    }
  }

  unregisterDataChangeListener(listener: DataChangeListener): void {
    const idx = this.listeners.indexOf(listener);
    if (idx >= 0) {
      this.listeners.splice(idx, 1);
    }
  }
}
