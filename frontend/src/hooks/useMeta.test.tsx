import { act, renderHook } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../lib/api-client';
import type { Meta } from '../types/api';
import { META_RETRY_DELAYS_MS, resetMetaCache, useMeta } from './useMeta';

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  resetMetaCache();
});

describe('useMeta', () => {
  it('retries after a failure and clears `failed` once the service answers', async () => {
    vi.useFakeTimers();
    const meta = { mode: 'degraded_demo' } as unknown as Meta;
    const spy = vi
      .spyOn(api, 'meta')
      .mockRejectedValueOnce(new Error('cold start'))
      .mockResolvedValue(meta);

    const { result } = renderHook(() => useMeta());
    await act(async () => {});
    expect(result.current.failed).toBe(true);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(META_RETRY_DELAYS_MS[0] ?? 0);
    });
    expect(spy).toHaveBeenCalledTimes(2);
    expect(result.current.failed).toBe(false);
    expect(result.current.meta).toBe(meta);
  });

  it('waits for the server to be up before asking for settings', async () => {
    vi.useFakeTimers();
    vi.spyOn(api, 'health')
      .mockRejectedValueOnce(new Error('asleep'))
      .mockResolvedValue({ status: 'ok' });
    const meta = vi.spyOn(api, 'meta').mockResolvedValue({ mode: 'live' } as unknown as Meta);

    const { result } = renderHook(() => useMeta());
    await act(async () => {});
    expect(meta).not.toHaveBeenCalled();
    expect(result.current.failed).toBe(true);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(META_RETRY_DELAYS_MS[0] ?? 0);
    });
    expect(meta).toHaveBeenCalledTimes(1);
    expect(result.current.failed).toBe(false);
  });

  it('stops retrying after the last delay', async () => {
    vi.useFakeTimers();
    const spy = vi.spyOn(api, 'meta').mockRejectedValue(new Error('down'));
    renderHook(() => useMeta());
    await act(async () => {
      await vi.advanceTimersByTimeAsync(META_RETRY_DELAYS_MS.reduce((a, b) => a + b, 0) + 120_000);
    });
    expect(spy).toHaveBeenCalledTimes(META_RETRY_DELAYS_MS.length + 1);
  });
});
