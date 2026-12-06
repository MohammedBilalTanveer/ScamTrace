import { Link } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { Accordion, Body, PageHead } from '../components/ui/Widgets';

export function AboutPage() {
  return (
    <>
      <PageHead eyebrow="About" title="About and method">
        How SCAMTRACE reaches its conclusions, and where it can be wrong.
      </PageHead>
      <Body>
        <div
          className="features"
          style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 260px), 1fr))' }}
        >
          {[
            {
              t: 'Rule checks',
              d: 'Measurable signals such as requests for codes, upfront fees, threats and unusual link structure.',
              i: 'list' as const,
            },
            {
              t: 'AI context reading',
              d: 'Understands intent and tactics when available. Its output is checked against your original text and anything unsupported is dropped.',
              i: 'sparkles' as const,
            },
            {
              t: 'Reputation services',
              d: 'Known-bad links, when switched on. No match does not mean safe.',
              i: 'globe' as const,
            },
          ].map((x) => (
            <article key={x.t} className="feature">
              <span className="icon-tile">
                <Icon name={x.i} />
              </span>
              <h2 style={{ fontSize: '1.25rem' }}>{x.t}</h2>
              <p>{x.d}</p>
            </article>
          ))}
        </div>
        <div className="section stack">
          <Accordion title="What the score means" defaultOpen>
            <p>
              The score is an indicator of how many warning signs were found. It is not the
              probability that something is a scam. Confidence is reported separately and reflects
              how complete the evidence was.
            </p>
          </Accordion>
          <Accordion title="Limits">
            <p>
              We cannot prove who sent a message. A message with no warning signs may still be a
              scam, and a genuine message can look suspicious. When unsure, verify through contact
              details you already trust.
            </p>
          </Accordion>
          <Accordion title="Do you open my links?">
            <p>No. Links are examined as text. We never visit them from our servers.</p>
          </Accordion>
        </div>
      </Body>
    </>
  );
}

export function PrivacyPage() {
  return (
    <>
      <PageHead eyebrow="Privacy" title="Privacy" />
      <Body>
        <div className="block">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="lock" />
            </span>
            <h2>What happens to your data</h2>
          </div>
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
      </Body>
    </>
  );
}

export function AccessibilityPage() {
  return (
    <>
      <PageHead eyebrow="Accessibility" title="Accessibility" />
      <Body>
        <div className="block">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="eye" />
            </span>
            <h2>Our commitment</h2>
          </div>
          <p>
            We aim to meet WCAG 2.2 level AA. Every feature works with a keyboard, has visible
            focus, labelled controls and text labels in addition to colour. Animations respect your
            reduced-motion setting, and the practice cases have no time limits.
          </p>
          <p>
            We have automated checks and manual keyboard review, but this does not prove perfect
            accessibility. If something blocks you, please tell us what and where.
          </p>
        </div>
      </Body>
    </>
  );
}

export function NotFoundPage() {
  return (
    <>
      <PageHead eyebrow="404" title="Page not found">
        We could not find that page.
      </PageHead>
      <Body>
        <div style={{ textAlign: 'center', padding: '2rem 0' }}>
          <span className="icon-tile amber" style={{ margin: '0 auto 1rem' }}>
            <Icon name="search" />
          </span>
          <p className="muted">The address may be mistyped, or the page may have moved.</p>
          <Link to="/" className="btn btn-primary">
            <Icon name="arrow-right" />
            Go home
          </Link>
        </div>
      </Body>
    </>
  );
}
