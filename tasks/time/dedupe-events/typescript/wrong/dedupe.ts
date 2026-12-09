import { WINDOW_MS } from "./limits.ts";

export function accept_event(event, clock, store, sink) {
  const now = clock.now();
  const prev = store.get(event.id);
  if (prev !== null && prev !== undefined && now <= prev + WINDOW_MS) return { accepted: false };
  store.set(event.id, now);
  sink.push(event);
  return { accepted: true };
}
