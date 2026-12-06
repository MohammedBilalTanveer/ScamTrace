import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { api } from '../../lib/api-client';
import { ApiError, toApiError } from '../../lib/errors';
import type { AnalysisResponse } from '../../types/api';

/** idle → validating → submitting → processing → completed | partial | failed | cancelled */
export type Phase =
  | 'idle'
  | 'validating'
  | 'submitting'
  | 'processing'
  | 'completed'
  | 'partial'
  | 'failed'
  | 'cancelled';

export type Submission =
  | { mode: 'text'; text: string }
  | { mode: 'url'; url: string }
  | { mode: 'email'; raw: string }
  | { mode: 'image'; file: File };

interface InvestigationValue {
  phase: Phase;
  result: AnalysisResponse | null;
  error: ApiError | null;
  submit: (s: Submission) => Promise<boolean>;
  cancel: () => void;
  /** Drops the result, error and any retained input from memory. */
  clear: () => void;
}

const Ctx = createContext<InvestigationValue | null>(null);

function dispatch(s: Submission, signal: AbortSignal): Promise<AnalysisResponse> {
  switch (s.mode) {
    case 'text':
      return api.analyzeText(s.text, signal);
    case 'url':
      return api.analyzeUrl(s.url, signal);
    case 'email':
      return api.analyzeEmail(s.raw, signal);
    case 'image':
      return api.analyzeImage(s.file, signal);
  }
}

/** Holds the active investigation in memory only: nothing is written to storage or URLs. */
export function InvestigationProvider({ children }: { children: ReactNode }) {
  const [phase, setPhase] = useState<Phase>('idle');
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const controller = useRef<AbortController | null>(null);
  const inFlight = useRef(false);

  const submit = useCallback(async (s: Submission) => {
    if (inFlight.current) return false; // ignore repeated submit clicks
    inFlight.current = true;
    const ctl = new AbortController();
    controller.current = ctl;
    setError(null);
    setResult(null);
    setPhase('submitting');
    try {
      const pending = dispatch(s, ctl.signal);
      setPhase('processing');
      const data = await pending;
      if (ctl.signal.aborted) return false; // cleared or cancelled meanwhile
      setResult(data);
      setPhase(data.status === 'completed' ? 'completed' : 'partial');
      return true;
    } catch (e) {
      const err = toApiError(e);
      setError(err);
      setPhase(err.code === 'CANCELLED' ? 'cancelled' : 'failed');
      return false;
    } finally {
      inFlight.current = false;
      controller.current = null;
    }
  }, []);

  const cancel = useCallback(() => controller.current?.abort(), []);

  const clear = useCallback(() => {
    controller.current?.abort();
    setResult(null);
    setError(null);
    setPhase('idle');
  }, []);

  const value = useMemo(
    () => ({ phase, result, error, submit, cancel, clear }),
    [phase, result, error, submit, cancel, clear],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useInvestigation(): InvestigationValue {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error('useInvestigation must be used inside InvestigationProvider');
  return ctx;
}
