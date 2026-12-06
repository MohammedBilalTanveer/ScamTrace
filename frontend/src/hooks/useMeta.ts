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

/** `meta` is null while loading or if the service is unreachable (`failed`). */
export function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    loadMeta()
      .then((m) => {
        if (active) setMeta(m);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, []);

  return { meta, failed, limits: meta?.limits ?? defaultLimits };
}
