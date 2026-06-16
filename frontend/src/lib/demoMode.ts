// Tiny global store tracking whether the UI is serving bundled demo data (because the
// live API was unreachable) or live data. Components subscribe to render the indicator.

type Listener = (active: boolean) => void;

let demoActive = false;
const listeners = new Set<Listener>();

export function isDemoMode(): boolean {
  return demoActive;
}

export function setDemoMode(active: boolean): void {
  if (demoActive === active) return;
  demoActive = active;
  listeners.forEach((l) => l(active));
}

export function subscribeDemoMode(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
