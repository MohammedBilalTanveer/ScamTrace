import type { Confidence, Verdict } from '../../types/api';
import { Icon, type IconName } from './Icon';

const icons: Record<Verdict, IconName> = {
  high_risk: 'octagon-alert',
  suspicious: 'alert',
  some_concerns: 'circle-alert',
  no_strong_indicators: 'info',
  inconclusive: 'help',
};

/** Risk is always text + icon + colour, never colour alone. */
export function RiskBadge({ verdict, label }: { verdict: Verdict; label: string }) {
  return (
    <span className={`badge badge-${verdict}`}>
      <Icon name={icons[verdict]} />
      {label}
    </span>
  );
}

const levels: Record<Confidence, number> = { low: 1, medium: 2, high: 3 };

/** Text label plus a 3-step meter; the meter is decorative (the text carries the meaning). */
export function ConfidenceLabel({ value }: { value: Confidence }) {
  return (
    <span className="conf-meter">
      <span className="bars" aria-hidden="true">
        {[1, 2, 3].map((n) => (
          <i key={n} data-on={n <= levels[value]} />
        ))}
      </span>
      <span>Confidence: {value.charAt(0).toUpperCase() + value.slice(1)}</span>
    </span>
  );
}
