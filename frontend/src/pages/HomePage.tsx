import { Link } from 'react-router-dom';

const pillars = [
  { t: 'Detect', d: 'Rule checks, link analysis and contextual AI look for known scam tactics.' },
  { t: 'Explain', d: 'See the exact words and signals behind every finding, not just a score.' },
  { t: 'Protect', d: 'Get clear next steps for what to do, and what to do if you already acted.' },
  { t: 'Educate', d: 'Practise on safe, fictional cases until the warning signs feel familiar.' },
];

export function HomePage() {
  return (
    <>
      <section className="hero" aria-labelledby="home-h">
        <p className="eyebrow">SCAMTRACE</p>
        <h1 id="home-h">Would you recognise a scam before it&apos;s too late?</h1>
        <p className="lead">
          Investigate suspicious messages, links, offers and emails. Understand the evidence. Learn
          exactly what to do next. <strong>Don&apos;t just detect scams. Outsmart them.</strong>
        </p>
        <div className="btn-row">
          <Link to="/investigate" className="btn btn-primary">
            I have something suspicious
          </Link>
          <Link to="/scenes" className="btn btn-secondary">
            I want to test my skills
          </Link>
        </div>
        <p className="hint">No account needed. What you submit is not stored.</p>
      </section>

      <section className="section" aria-labelledby="preview-h">
        <h2 id="preview-h">A taste of the investigation</h2>
        <div className="card">
          <p className="label">Fictional sample message</p>
          <p style={{ overflowWrap: 'anywhere' }}>
            &ldquo;Your account will be blocked today. Update at{' '}
            <span className="marker-sample">northfield-kyc-update.example</span> and enter the OTP we
            send.&rdquo;
          </p>
          <p className="muted">
            SCAMTRACE would flag a threat, a lookalike address and a request for a code, show each
            one in the text, and explain the safer step.
          </p>
          <Link to="/scenes/account-suspension-alert" className="btn btn-secondary">
            Try this case yourself
          </Link>
        </div>
      </section>

      <section className="section" aria-labelledby="pillars-h">
        <h2 id="pillars-h">How it helps</h2>
        <div className="grid grid-4">
          {pillars.map((p) => (
            <div key={p.t} className="card" style={{ marginTop: 0 }}>
              <h3>{p.t}</h3>
              <p className="muted">{p.d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section" aria-labelledby="trust-h">
        <h2 id="trust-h">Honest by design</h2>
        <ul>
          <li>The score is an indicator, not a probability that something is a scam.</li>
          <li>Finding nothing does not prove a message is safe. We say so every time.</li>
          <li>We never open the links you submit, and we do not keep your content.</li>
          <li>Practice cases are fictional and clearly labelled.</li>
        </ul>
        <p>
          <Link to="/about">How we work</Link> · <Link to="/privacy">Privacy</Link>
        </p>
      </section>
    </>
  );
}
