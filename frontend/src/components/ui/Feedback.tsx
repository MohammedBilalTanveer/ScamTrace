import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

export function ErrorState({
  title = 'Something went wrong',
  message,
  onRetry,
  children,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
  children?: ReactNode;
}) {
  return (
    <div className="notice danger" role="alert">
      <strong>{title}</strong>
      <p style={{ margin: '0.3rem 0 0' }}>{message}</p>
      {children}
      {onRetry && (
        <div className="btn-row">
          <button type="button" className="btn btn-secondary" onClick={onRetry}>
            Try again
          </button>
        </div>
      )}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="card">
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function PrivacyNotice({ lookup = false }: { lookup?: boolean }) {
  return (
    <p className="notice" id="privacy-note">
      <strong>Privacy:</strong> what you submit is analysed and then discarded. We do not store it,
      and it stays out of web addresses and logs. Do not include passwords or card numbers.{' '}
      {lookup && (
        <>
          <strong>Link checks:</strong> if a reputation service is switched on, only the link may
          be sent to it, and the report will say so.{' '}
        </>
      )}
      <Link to="/privacy">Read more</Link>
    </p>
  );
}
