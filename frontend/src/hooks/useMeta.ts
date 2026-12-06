import { useEffect, useState } from 'react';
import { api } from '../lib/api-client';
import { defaultLimits } from '../lib/config';
import type { Meta } from '../types/api';

/** Fetches `/api/v1/meta` once. `meta` is null if the service is unreachable. */
export function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const ctl = new AbortController();
    api
      .meta(ctl.signal)
      .then(setMeta)
      .catch(() => {
        if (!ctl.signal.aborted) setFailed(true);
      });
    return () => ctl.abort();
  }, []);

  return { meta, failed, limits: meta?.limits ?? defaultLimits };
}
