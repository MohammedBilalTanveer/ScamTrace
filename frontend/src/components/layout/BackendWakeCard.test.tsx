import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../../lib/api-client';
import { META_RETRY_DELAYS_MS } from '../../lib/backend-status';
import type { Meta } from '../../types/api';

// setup.ts stubs the card for page tests; this file tests the real one.
const { BackendWakeCard, WAKE_CARD_DELAY_MS, WAKE_READY_HOLD_MS } =
  await vi.importActual<typeof import('./BackendWakeCard')>('./BackendWakeCard');

const META = { mode: 'live' } as unknown as Meta;
const advance = (ms: number) =>
  act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });

/** A promise the test resolves by hand, to model a request that hangs while the server wakes. */
function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => (resolve = r));
  return { promise, resolve };
}

const step = (i: number) => screen.getAllByRole('listitem')[i];

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe('BackendWakeCard', () => {
  it('never appears when the server answers quickly', async () => {
    vi.useFakeTimers();
    vi.spyOn(api, 'meta').mockResolvedValue(META);
    render(<BackendWakeCard />);
    await advance(WAKE_CARD_DELAY_MS * 3);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('appears while the server sleeps, tracks real steps and closes itself when ready', async () => {
    // Fake performance.now too, so the elapsed-seconds counter follows the fake clock.
    vi.useFakeTimers({
      toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'performance'],
    });
    const health = deferred<{ status: string }>();
    const meta = deferred<Meta>();
    vi.spyOn(api, 'health').mockReturnValue(health.promise);
    vi.spyOn(api, 'meta').mockReturnValue(meta.promise);

    render(<BackendWakeCard />);
    await advance(WAKE_CARD_DELAY_MS - 100);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    await advance(200);
    const dialog = screen.getByRole('dialog', { name: /server is waking up/i });
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(step(0)).toHaveTextContent('in progress');
    expect(screen.getByRole('button', { name: /browse while it wakes up/i })).toHaveFocus();

    await advance(3_000);
    expect(screen.getByText(/^Waiting \d+ s$/)).toHaveTextContent('Waiting 4 s');

    await act(async () => health.resolve({ status: 'ok' }));
    expect(step(0)).toHaveTextContent('done');
    expect(step(1)).toHaveTextContent('in progress');

    await act(async () => meta.resolve(META));
    expect(screen.getByRole('heading', { name: 'The server is ready' })).toBeInTheDocument();

    await advance(WAKE_READY_HOLD_MS + 50);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('collapses to a status pill (button or Escape) and can be reopened', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.spyOn(api, 'health').mockReturnValue(new Promise(() => {}));
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });

    render(<BackendWakeCard />);
    await advance(WAKE_CARD_DELAY_MS + 10);
    await user.click(screen.getByRole('button', { name: /browse while it wakes up/i }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    const pill = screen.getByRole('button', { name: /server waking up/i });
    await user.click(pill);
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /server waking up/i })).toBeInTheDocument();
  });

  it('offers "Try again" when the server stays unreachable, and recovers', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const health = vi.spyOn(api, 'health').mockRejectedValue(new Error('down'));
    vi.spyOn(api, 'meta').mockResolvedValue(META);
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });

    render(<BackendWakeCard />);
    await advance(META_RETRY_DELAYS_MS.reduce((a, b) => a + b, 0) + 1_000);
    expect(screen.getByRole('heading', { name: /isn't responding/i })).toBeInTheDocument();

    health.mockResolvedValue({ status: 'ok' });
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await advance(10);
    expect(screen.getByRole('heading', { name: 'The server is ready' })).toBeInTheDocument();
  });
});
