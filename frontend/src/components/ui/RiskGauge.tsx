import { useId } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * Semicircular dial for the 0-100 indicator score. The number is also exposed as text for
 * assistive tech; the arc is decorative. Colour is never the only signal: the verdict label
 * sits beside it.
 */
export function RiskGauge({ score }: { score: number | null }) {
  const { t } = useTranslation();
  const gid = useId();
  const value = score === null ? 0 : Math.max(0, Math.min(100, score));
  return (
    <div className="gauge">
      <svg
        viewBox="0 0 200 124"
        role="img"
        aria-label={score === null ? t('gauge.none') : t('gauge.label', { value })}
      >
        <defs>
          <linearGradient id={gid} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#46d7d0" />
            <stop offset="50%" stopColor="#a66bff" />
            <stop offset="78%" stopColor="#ffc35a" />
            <stop offset="100%" stopColor="#ff8a92" />
          </linearGradient>
        </defs>
        <path
          d="M20 100 A80 80 0 0 1 180 100"
          pathLength={100}
          fill="none"
          stroke="#1f2c4d"
          strokeWidth="14"
          strokeLinecap="round"
        />
        {score !== null && value > 0 && (
          <path
            d="M20 100 A80 80 0 0 1 180 100"
            pathLength={100}
            fill="none"
            stroke={`url(#${gid})`}
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={`${value} 100`}
          />
        )}
        <text x="100" y="92" textAnchor="middle" className="gauge-num" aria-hidden="true">
          {score === null ? '–' : value}
        </text>
        <text x="100" y="114" textAnchor="middle" className="gauge-sub" aria-hidden="true">
          {score === null ? t('gauge.noScore') : t('gauge.outOf')}
        </text>
      </svg>
    </div>
  );
}
