import { useId } from 'react';

/**
 * Semicircular dial for the 0-100 indicator score. The number is also rendered as text for
 * assistive tech; the arc is decorative. Colour is never the only signal: the verdict label
 * sits beside it.
 */
export function RiskGauge({ score }: { score: number | null }) {
  const gid = useId();
  const value = score === null ? 0 : Math.max(0, Math.min(100, score));
  return (
    <div className="gauge">
      <svg
        viewBox="0 0 200 124"
        role="img"
        aria-label={score === null ? 'No score available' : `Indicator score ${value} out of 100`}
      >
        <defs>
          <linearGradient id={gid} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#2dd4bf" />
            <stop offset="50%" stopColor="#a78bfa" />
            <stop offset="78%" stopColor="#fbbf24" />
            <stop offset="100%" stopColor="#ff7d73" />
          </linearGradient>
        </defs>
        <path
          d="M20 100 A80 80 0 0 1 180 100"
          pathLength={100}
          fill="none"
          stroke="#252f63"
          strokeWidth="16"
          strokeLinecap="round"
        />
        {score !== null && value > 0 && (
          <path
            d="M20 100 A80 80 0 0 1 180 100"
            pathLength={100}
            fill="none"
            stroke={`url(#${gid})`}
            strokeWidth="16"
            strokeLinecap="round"
            strokeDasharray={`${value} 100`}
          />
        )}
        {[0, 25, 50, 75, 100].map((t) => {
          const a = Math.PI * (1 - t / 100);
          return (
            <line
              key={t}
              x1={100 + 66 * Math.cos(a)}
              y1={100 - 66 * Math.sin(a)}
              x2={100 + 58 * Math.cos(a)}
              y2={100 - 58 * Math.sin(a)}
              stroke="#8d9bd0"
              strokeWidth="2"
            />
          );
        })}
        <text x="100" y="92" textAnchor="middle" className="gauge-num" aria-hidden="true">
          {score === null ? 'n/a' : value}
        </text>
        <text x="100" y="114" textAnchor="middle" className="gauge-sub" aria-hidden="true">
          {score === null ? 'no score' : 'out of 100'}
        </text>
      </svg>
    </div>
  );
}
