import { api } from './api-client';
import type { Meta } from '../types/api';

/**
 * One shared view of whether the backend is reachable, used by the wake-up card and by every
 * component that needs `/api/v1/meta`.
 *
 * A free Render service sleeps when idle and takes roughly 30–60 s to wake. The check runs in two
 * real steps, so the progress shown to the user is accurate rather than simulated:
 *   1. `connecting` → `GET /health/live` (the server process is up)
 *   2. `loading`    → `GET /api/v1/meta` (languages, limits, mode)
 *   3. `ready`
 * Failed steps are retried with backoff for a few minutes, then `unreachable` until `retry()`.
 * Nothing about the user or their content is sent or stored.
 */
export type BackendPhase = 'connecting' | 'loading' | 'ready' | 'unreachable';

export interface BackendStatus {
  phase: BackendPhase;
  meta: Meta | null;
  /** Failed attempts in the current run (any step). */
  failures: number;
  /** `performance.now()` when the current run started; null before the first check. */
  startedAt: number | null;
}

/** Waits between attempts after a failure (about 4 minutes in total). */
export const META_RETRY_DELAYS_MS = [5_000, 10_000, 15_000, 20_000, 30_000, 30_000, 30_000, 60_000];

const initial: BackendStatus = { phase: 'connecting', meta: null, failures: 0, startedAt: null };
let state: BackendStatus = initial;
let run = 0; // bumped on every (re)start so stale attempts and timers are ignored
let timer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();

function set(patch: Partial<BackendStatus>) {
  state = { ...state, ...patch };
  listeners.forEach((l) => l());
}

async function attempt(id: number) {
  try {
    if (state.phase === 'connecting') {
      await api.health();
      if (id !== run) return;
      set({ phase: 'loading' });
    }
    const meta = await api.meta();
    if (id !== run) return;
    set({ phase: 'ready', meta });
  } catch {
    if (id !== run) return;
    const failures = state.failures + 1;
    const delay = META_RETRY_DELAYS_MS[failures - 1];
    if (delay === undefined) {
      set({ phase: 'unreachable', failures });
      return;
    }
    set({ failures });
    timer = setTimeout(() => void attempt(id), delay);
  }
}

/** Starts the check once per page load; later calls do nothing unless it was reset. */
export function startBackendCheck() {
  if (state.startedAt !== null) return;
  restart();
}

function restart() {
  clearTimeout(timer);
  run += 1;
  state = { ...initial, startedAt: performance.now() };
  listeners.forEach((l) => l());
  void attempt(run);
}

/** Starts a fresh run (e.g. "Try again" after `unreachable`). Keeps the last good meta. */
export function retryBackendCheck() {
  const meta = state.meta;
  restart();
  if (meta) set({ meta });
}

export function getBackendStatus(): BackendStatus {
  return state;
}

export function subscribeBackendStatus(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Test helper: cancel timers and forget everything. */
export function resetBackendStatus() {
  clearTimeout(timer);
  run += 1;
  state = initial;
  listeners.forEach((l) => l());
}
