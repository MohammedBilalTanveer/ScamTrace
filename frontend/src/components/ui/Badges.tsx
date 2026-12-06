import type { Confidence, Verdict } from '../../types/api';

const icons: Record<Verdict, string> = {
  high_risk: '⛔',
  suspicious: '⚠️',
  some_concerns: '❗',
  no_strong_indicators: 'ℹ️',
  inconclusive: '❔',
};

/** Risk is always text + icon + colour, never colour alone. */
export function RiskBadge({ verdict, label }: { verdict: Verdict; label: string }) {
  return (
    <span className={`badge badge-${verdict}`}>
      <span aria-hidden="true">{icons[verdict]}</span>
      {label}
    </span>
  );
}

export function ConfidenceLabel({ value }: { value: Confidence }) {
  return (
    <span className="badge" style={{ color: 'var(--info)' }}>
      Confidence: {value.charAt(0).toUpperCase() + value.slice(1)}
    </span>
  );
}
