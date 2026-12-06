import { Link } from 'react-router-dom';

export function AboutPage() {
  return (
    <div className="stack">
      <h1>About and method</h1>
      <p className="lead">How SCAMTRACE reaches its conclusions, and where it can be wrong.</p>
      <div className="card">
        <h2>Three sources of evidence</h2>
        <ol>
          <li>
            <strong>Rule checks</strong> for measurable signals such as requests for codes,
            upfront fees, threats and unusual link structure.
          </li>
          <li>
            <strong>AI context reading</strong> to understand intent and tactics, when available.
            Its output is checked against your original text and anything unsupported is dropped.
          </li>
          <li>
            <strong>Reputation services</strong> for known-bad links, when switched on. No match
            does not mean safe.
          </li>
        </ol>
        <h2>What the score means</h2>
        <p>
          The score is an indicator of how many warning signs were found. It is not the
          probability that something is a scam. Confidence is reported separately and reflects how
          complete the evidence was.
        </p>
        <h2>Limits</h2>
        <p>
          We cannot prove who sent a message. A message with no warning signs may still be a scam,
          and a genuine message can look suspicious. When unsure, verify through contact details
          you already trust.
        </p>
      </div>
    </div>
  );
}

export function PrivacyPage() {
  return (
    <div className="stack">
      <h1>Privacy</h1>
      <div className="card">
        <ul>
          <li>No account is needed.</li>
          <li>
            What you submit (text, links, emails, screenshots) is analysed and then discarded. It
            is not saved on our servers by default and is kept out of web addresses and logs.
          </li>
          <li>This site does not store your submissions in your browser.</li>
          <li>
            If a link reputation service is enabled, the link (not your message) may be sent to
            that service. Each report states whether this happened.
          </li>
          <li>
            Use <strong>Clear this investigation</strong> on the report to remove it from this
            page immediately.
          </li>
          <li>Please never include passwords, card numbers or OTPs in anything you submit.</li>
        </ul>
      </div>
    </div>
  );
}

export function AccessibilityPage() {
  return (
    <div className="stack">
      <h1>Accessibility</h1>
      <div className="card">
        <p>
          We aim to meet WCAG 2.2 level AA. Every feature works with a keyboard, has visible focus,
          labelled controls and text labels in addition to colour. Animations respect your
          reduced-motion setting, and the practice cases have no time limits.
        </p>
        <p>
          We have automated checks and manual keyboard review, but this does not prove perfect
          accessibility. If something blocks you, please tell us what and where.
        </p>
      </div>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="stack">
      <h1>Page not found</h1>
      <p>We could not find that page.</p>
      <Link to="/" className="btn btn-primary">
        Go home
      </Link>
    </div>
  );
}
