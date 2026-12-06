import { useEffect, useState } from 'react';
import { api } from '../lib/api-client';
import { defaultLimits } from '../lib/config';
import type { Meta } from '../types/api';

/**
 * `/api/v1/meta` is fetched at most once per page load and shared by every component that
 * needs it (form, relay, coach). A failed request is not cached, so a later mount retries.
 */
let cached: Promise<Meta> | null = null;

function loadMeta(): Promise<Meta> {
  if (!cached) {
    cached = api.meta().catch((e: unknown) => {
      cached = null;
      throw e;
    });
  }
  return cached;
}

/** Test helper: forget the shared result. */
export function resetMetaCache() {
  cached = null;
}

/**
 * Retry delays after a failed `/meta` request. A sleeping free-tier backend can take about a
 * minute to wake, so the page keeps trying for a few minutes and clears the "offline" notice as
 * soon as the service answers.
 */
export const META_RETRY_DELAYS_MS = [5_000, 10_000, 15_000, 20_000, 30_000, 30_000, 30_000, 60_000];

/** `meta` is null while loading or if the service is unreachable (`failed`). */
export function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let attempt = 0;

    const run = () => {
      loadMeta()
        .then((m) => {
          if (!active) return;
          setMeta(m);
          setFailed(false);
        })
        .catch(() => {
          if (!active) return;
          setFailed(true);
          const delay = META_RETRY_DELAYS_MS[attempt++];
          if (delay !== undefined) timer = setTimeout(run, delay);
        });
    };
    run();

    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, []);

  return { meta, failed, limits: meta?.limits ?? defaultLimits };
}
