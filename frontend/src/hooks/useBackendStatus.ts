import { useEffect, useSyncExternalStore } from 'react';
import {
  getBackendStatus,
  startBackendCheck,
  subscribeBackendStatus,
  type BackendStatus,
} from '../lib/backend-status';

/** Subscribes to the shared backend status and makes sure the check has started. */
export function useBackendStatus(): BackendStatus {
  const status = useSyncExternalStore(subscribeBackendStatus, getBackendStatus, getBackendStatus);
  useEffect(() => {
    startBackendCheck();
  }, []);
  return status;
}
