import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { Icon, type IconName } from './Icon';

/* ---------- PageHead: full-bleed gradient header band ---------- */
export function PageHead({
  eyebrow,
  title,
  children,
}: {
  eyebrow?: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <header className="page-hero">
      <div className="container">
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {children && <p className="lead">{children}</p>}
      </div>
    </header>
  );
}

/** Full-bleed section band; content sits in the centred container. */
export function Band({
  tone,
  className = '',
  children,
  ...rest
}: {
  tone?: 'tint' | 'teal' | 'deep' | 'cta';
  className?: string;
  children: ReactNode;
  'aria-labelledby'?: string;
  id?: string;
}) {
  return (
    <section className={`band${tone ? ` band--${tone}` : ''} ${className}`.trim()} {...rest}>
      <div className="container">{children}</div>
    </section>
  );
}

/** Standard inner-page body wrapper. */
export function Body({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`container page-body ${className}`.trim()}>{children}</div>;
}

/* ---------- Accordion (native details: keyboard + SR support for free) ---------- */
export function Accordion({
  title,
  children,
  defaultOpen = false,
}: {
  title: string;
  children: ReactNode;
  defaultOpen?: boolean;
}) {
  return (
    <details className="accordion" open={defaultOpen}>
      <summary>
        {title}
        <Icon name="chevron-down" />
      </summary>
      <div className="acc-body">{children}</div>
    </details>
  );
}

/* ---------- Switch ---------- */
export function Switch({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <label className="switch">
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span className="switch-track" aria-hidden="true" />
      {label}
    </label>
  );
}

/* ---------- Tooltip: opens on hover/focus/click, Esc closes; content only rendered when open ---------- */
export function Tip({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <span
      className="tip"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}
    >
      <button
        type="button"
        className="tip-btn"
        aria-label={label}
        aria-describedby={open ? id : undefined}
        aria-expanded={open}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onClick={() => setOpen((o) => !o)}
      >
        <Icon name="help" />
      </button>
      {open && (
        <span role="tooltip" id={id} className="tip-bubble">
          {children}
        </span>
      )}
    </span>
  );
}

/* ---------- Drawer: native modal <dialog> traps focus, closes on Esc, restores focus ---------- */
export function Drawer({
  open,
  onClose,
  title,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dlg = ref.current;
    if (!dlg || typeof dlg.showModal !== 'function') return;
    if (open && !dlg.open) dlg.showModal();
    if (!open && dlg.open) dlg.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="drawer"
      aria-labelledby={titleId}
      onClose={onClose}
      onClick={(e) => e.target === ref.current && onClose()}
    >
      {open && (
        <div className="drawer-inner">
          <div className="drawer-head">
            <h2 id={titleId}>{title}</h2>
            <button
              type="button"
              className="btn btn-secondary btn-icon"
              onClick={onClose}
              aria-label="Close panel"
            >
              <Icon name="x" />
            </button>
          </div>
          <div className="drawer-body" tabIndex={0}>
            {children}
          </div>
        </div>
      )}
    </dialog>
  );
}

/* ---------- Toasts (polite live region) ---------- */
interface Toast {
  id: number;
  text: string;
  tone: 'ok' | 'warn';
}
const ToastCtx = createContext<(text: string, tone?: Toast['tone']) => void>(() => undefined);
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const next = useRef(1);
  const push = useCallback((text: string, tone: Toast['tone'] = 'ok') => {
    const id = next.current++;
    setToasts((t) => [...t.slice(-2), { id, text, tone }]);
    window.setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 6000);
  }, []);
  const value = useMemo(() => push, [push]);
  return (
    <ToastCtx.Provider value={value}>
      {children}
      <div className="toasts" role="status" aria-live="polite" aria-atomic="false">
        {toasts.map((t) => (
          <div key={t.id} className="toast" data-tone={t.tone}>
            <Icon name={t.tone === 'ok' ? 'check-circle' : 'alert'} />
            <span>{t.text}</span>
            <button
              type="button"
              className="btn btn-quiet btn-sm"
              onClick={() => setToasts((x) => x.filter((y) => y.id !== t.id))}
              aria-label="Dismiss notification"
            >
              <Icon name="x" />
            </button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

/* ---------- Scroll reveal (transform only, respects reduced motion, safe without IntersectionObserver) ---------- */
export function Reveal({ children, className = '' }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<{ armed: boolean; seen: boolean }>({
    armed: false,
    seen: false,
  });

  useEffect(() => {
    const el = ref.current;
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (!el || reduce || typeof IntersectionObserver === 'undefined') return;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting) {
          setState((s) => ({ ...s, seen: true }));
          io.disconnect();
        }
      },
      { rootMargin: '0px 0px -8% 0px' },
    );
    setState({ armed: true, seen: false });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <div
      ref={ref}
      className={`reveal ${className}`.trim()}
      data-armed={state.armed}
      data-in={state.seen}
    >
      {children}
    </div>
  );
}

/* ---------- Step list (analysis progress, case stepper) ---------- */
export function Steps({
  steps,
  current,
  label,
  className = 'run-steps',
}: {
  steps: { label: string; icon?: IconName }[];
  /** index of the current step; steps before it are done. -1 = none started */
  current: number;
  label: string;
  className?: string;
}) {
  return (
    <ol className={className} aria-label={label}>
      {steps.map((s, i) => {
        const state = i < current ? 'done' : i === current ? 'current' : 'todo';
        return (
          <li
            key={s.label}
            data-state={state}
            aria-current={state === 'current' ? 'step' : undefined}
          >
            <Icon name={state === 'done' ? 'check' : (s.icon ?? 'clock')} />
            {s.label}
            {state === 'done' && <span className="sr-only"> (done)</span>}
          </li>
        );
      })}
    </ol>
  );
}

export function Skeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div aria-hidden="true">
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className="skeleton" style={{ width: `${100 - i * 14}%` }} />
      ))}
    </div>
  );
}
