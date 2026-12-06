import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { useBackendStatus } from '../../hooks/useBackendStatus';
import { getBackendStatus, retryBackendCheck, type BackendPhase } from '../../lib/backend-status';
import { Icon } from '../ui/Icon';

/** The card appears only if the backend has not answered within this time (fast loads never see it). */
export const WAKE_CARD_DELAY_MS = 1_500;
/** How long "The server is ready" stays on screen before the card closes by itself. */
export const WAKE_READY_HOLD_MS = 1_400;

type StepState = 'done' | 'active' | 'pending';

function stepStates(phase: BackendPhase): [StepState, StepState, StepState] {
  if (phase === 'ready') return ['done', 'done', 'done'];
  if (phase === 'loading') return ['done', 'active', 'pending'];
  return ['active', 'pending', 'pending'];
}

/** Estimated, not measured: eases towards 92 % over the usual 30–60 s wake, 100 % once ready. */
function progressPercent(phase: BackendPhase, seconds: number) {
  if (phase === 'ready') return 100;
  const eased = Math.round(92 * (1 - Math.exp(-seconds / 22)));
  return Math.max(phase === 'loading' ? 75 : 6, eased);
}

const FOCUSABLE = 'button:not([disabled]), [href], [tabindex]:not([tabindex="-1"])';

/**
 * Explains a sleeping backend instead of leaving the page silently broken. Shown on any route
 * when `/health/live` + `/api/v1/meta` have not answered after {@link WAKE_CARD_DELAY_MS}. Users
 * can collapse it to a small status pill and keep browsing; it closes by itself once the server
 * is ready, and offers "Try again" if the server stays unreachable.
 */
export function BackendWakeCard() {
  const { t } = useTranslation();
  const { phase, startedAt } = useBackendStatus();
  const [shown, setShown] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [finished, setFinished] = useState(false);
  const [now, setNow] = useState(() => performance.now());
  const card = useRef<HTMLDivElement>(null);
  const returnFocus = useRef<Element | null>(null);

  // Show only when the backend is slow to answer.
  useEffect(() => {
    if (shown || phase === 'ready' || startedAt === null) return;
    const wait = Math.max(0, WAKE_CARD_DELAY_MS - (performance.now() - startedAt));
    // Re-check the live status: it may have turned ready since this effect ran.
    const id = setTimeout(() => {
      if (getBackendStatus().phase !== 'ready') setShown(true);
    }, wait);
    return () => clearTimeout(id);
  }, [phase, shown, startedAt]);

  // Close by itself shortly after the server is ready.
  useEffect(() => {
    if (!shown || phase !== 'ready') return;
    const id = setTimeout(() => setFinished(true), WAKE_READY_HOLD_MS);
    return () => clearTimeout(id);
  }, [phase, shown]);

  const waiting = shown && !finished && (phase === 'connecting' || phase === 'loading');
  useEffect(() => {
    if (!waiting) return;
    setNow(performance.now());
    const id = setInterval(() => setNow(performance.now()), 1_000);
    return () => clearInterval(id);
  }, [waiting]);

  const cardOpen = shown && !finished && !collapsed;

  // Modal behaviour while open: focus moves in, page scroll is locked, focus returns on close.
  useEffect(() => {
    if (!cardOpen) return;
    returnFocus.current = document.activeElement;
    card.current?.querySelector<HTMLElement>(FOCUSABLE)?.focus();
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = overflow;
      const back = returnFocus.current;
      if (back instanceof HTMLElement && back.isConnected) back.focus();
    };
  }, [cardOpen]);

  const collapse = useCallback(() => setCollapsed(true), []);
  const retry = useCallback(() => {
    setCollapsed(false);
    retryBackendCheck();
  }, []);

  if (!shown || finished) return null;

  const seconds = startedAt === null ? 0 : Math.max(0, Math.floor((now - startedAt) / 1000));
  const elapsed = t('wake.seconds', { seconds });

  if (collapsed) {
    const label =
      phase === 'ready'
        ? t('wake.pill.ready')
        : phase === 'unreachable'
          ? t('wake.pill.failed')
          : t('wake.pill.waking');
    return (
      <div className="wake-pill" data-phase={phase}>
        <button
          type="button"
          className="wake-pill-btn"
          aria-haspopup="dialog"
          onClick={() => setCollapsed(false)}
          disabled={phase === 'ready'}
        >
          <span className={`wake-dot wake-dot-${phase}`} aria-hidden="true" />
          <span>{label}</span>
          {waiting && (
            <span className="wake-pill-time" aria-hidden="true">
              {elapsed}
            </span>
          )}
        </button>
        <p className="sr-only" role="status">
          {label}
        </p>
      </div>
    );
  }

  const failed = phase === 'unreachable';
  const states = stepStates(phase);
  const steps = [t('wake.steps.wake'), t('wake.steps.settings'), t('wake.steps.ready')];
  const announce = failed
    ? t('wake.failedTitle')
    : phase === 'ready'
      ? t('wake.readyTitle')
      : phase === 'loading'
        ? t('wake.steps.settings')
        : t('wake.steps.wake');

  // Keep Tab inside the card; Escape collapses it to the status pill.
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === 'Escape' && phase !== 'ready') {
      e.preventDefault();
      collapse();
      return;
    }
    if (e.key !== 'Tab' || !card.current) return;
    const items = Array.from(card.current.querySelectorAll<HTMLElement>(FOCUSABLE));
    if (items.length === 0) {
      e.preventDefault();
      return;
    }
    const first = items[0]!;
    const last = items[items.length - 1]!;
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  };

  return (
    <div className="wake-overlay" data-phase={phase}>
      <div
        ref={card}
        className="wake-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="wake-title"
        aria-describedby="wake-body"
        tabIndex={-1}
        onKeyDown={onKeyDown}
      >
        <div className="wake-emblem" aria-hidden="true">
          <span className="brand-mark">
            <Icon name={failed ? 'alert' : phase === 'ready' ? 'check' : 'search'} />
          </span>
        </div>
        <p className="wake-eyebrow">SCAMTRACE</p>
        <h2 id="wake-title" className="wake-title">
          {failed
            ? t('wake.failedTitle')
            : phase === 'ready'
              ? t('wake.readyTitle')
              : t('wake.title')}
        </h2>
        <p id="wake-body" className="wake-body">
          {failed ? t('wake.failedBody') : phase === 'ready' ? t('wake.readyBody') : t('wake.body')}
        </p>

        {!failed && (
          <>
            <div className="wake-progress" aria-hidden="true">
              <span style={{ width: `${progressPercent(phase, seconds)}%` }} />
            </div>
            {phase !== 'ready' && (
              <p className="wake-elapsed" aria-hidden="true">
                {t('wake.waiting', { seconds })}
              </p>
            )}
            <ol className="wake-steps">
              {steps.map((label, i) => {
                const state = states[i]!;
                return (
                  <li key={label} data-state={state}>
                    <span className="wake-step-icon" aria-hidden="true">
                      {state === 'done' ? <Icon name="check" /> : <span />}
                    </span>
                    <span>{label}</span>
                    <span className="sr-only"> ({t(`wake.state.${state}`)})</span>
                  </li>
                );
              })}
            </ol>
          </>
        )}

        <p className="sr-only" role="status">
          {announce}
        </p>

        {failed ? (
          <div className="wake-actions">
            <button type="button" className="btn btn-primary" onClick={retry}>
              <Icon name="refresh" />
              {t('wake.retry')}
            </button>
            <button type="button" className="btn btn-quiet" onClick={collapse}>
              {t('wake.continue')}
            </button>
          </div>
        ) : (
          phase !== 'ready' && (
            <div className="wake-actions">
              <button type="button" className="btn btn-quiet wake-browse" onClick={collapse}>
                <Icon name="layers" />
                {t('wake.browse')}
              </button>
              <p className="wake-hint">{t('wake.browseHint')}</p>
            </div>
          )
        )}
      </div>
    </div>
  );
}
