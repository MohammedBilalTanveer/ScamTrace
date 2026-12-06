import { Link } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { Reveal } from '../components/ui/Widgets';

const pillars: { t: string; d: string; icon: IconName }[] = [
  { t: 'Detect', d: 'Rule checks, link analysis and contextual AI look for known scam tactics.', icon: 'search' },
  { t: 'Explain', d: 'See the exact words and signals behind every finding, not just a score.', icon: 'eye' },
  { t: 'Protect', d: 'Get clear next steps for what to do, and what to do if you already acted.', icon: 'shield-check' },
  { t: 'Educate', d: 'Practise on safe, fictional cases until the warning signs feel familiar.', icon: 'lightbulb' },
];

const steps: { t: string; d: string; icon: IconName }[] = [
  { t: 'Bring it in', d: 'Paste a message, link or email, or upload a screenshot.', icon: 'upload' },
  { t: 'Inspect the evidence', d: 'Open the Decoder Lens to see the exact words behind each flag.', icon: 'eye' },
  { t: 'Trace the playbook', d: 'Scam DNA shows the likely sequence from lure to impact.', icon: 'target' },
  { t: 'Act safely', d: 'Get a short plan, and share a privacy-safe warning with family.', icon: 'users' },
];

function PhoneMock() {
  return (
    <div className="phone" aria-hidden="true">
      <div className="phone-screen">
        <div className="phone-bar">
          <span>9:41</span>
          <span>Fictional sample</span>
        </div>
        <div className="phone-contact">
          <span className="avatar">
            <Icon name="bank" />
          </span>
          <span>NORTHFIELD BANK</span>
        </div>
        <p className="bubble">
          Your KYC has expired. <span className="hl">Your account will be blocked today.</span> Update
          now at <span className="hl">northfield-kyc-update.example</span>
        </p>
        <p className="bubble">
          Enter your password and <span className="hl">the OTP we send</span> to verify.
        </p>
        <div className="flag-chips">
          <span className="flag-chip">
            <Icon name="alert" />
            Threat
          </span>
          <span className="flag-chip">
            <Icon name="link" />
            Lookalike link
          </span>
          <span className="flag-chip">
            <Icon name="key" />
            Asks for code
          </span>
        </div>
      </div>
    </div>
  );
}

export function HomePage() {
  return (
    <>
      <section className="hero" aria-labelledby="home-h">
        <div>
          <p className="eyebrow">SCAMTRACE</p>
          <h1 id="home-h">
            Would you recognise a scam <span className="grad">before it&apos;s too late?</span>
          </h1>
          <p className="lead">
            Investigate suspicious messages, links, offers and emails. Understand the evidence.
            Learn exactly what to do next. <strong>Don&apos;t just detect scams. Outsmart them.</strong>
          </p>
          <div className="btn-row">
            <Link to="/investigate" className="btn btn-primary">
              <Icon name="search" />
              I have something suspicious
            </Link>
            <Link to="/scenes" className="btn btn-secondary">
              <Icon name="target" />
              I want to test my skills
            </Link>
          </div>
          <ul className="trust-row">
            <li>
              <Icon name="lock" />
              No account needed
            </li>
            <li>
              <Icon name="shield-check" />
              What you submit is not stored
            </li>
            <li>
              <Icon name="link" />
              Links are never opened
            </li>
          </ul>
        </div>
        <PhoneMock />
      </section>

      <section className="section" aria-labelledby="preview-h">
        <Reveal>
          <div className="card card-hi">
            <div className="card-head">
              <span className="icon-tile amber">
                <Icon name="eye" />
              </span>
              <h2 id="preview-h">A taste of the investigation</h2>
            </div>
            <p className="label">Fictional sample message</p>
            <blockquote className="quote" style={{ marginBottom: '1rem' }}>
              &ldquo;Your account will be blocked today. Update at{' '}
              <span className="marker-sample">northfield-kyc-update.example</span> and enter the OTP
              we send.&rdquo;
            </blockquote>
            <p className="muted">
              SCAMTRACE would flag a threat, a lookalike address and a request for a code, show each
              one in the text, and explain the safer step.
            </p>
            <Link to="/scenes/account-suspension-alert" className="btn btn-secondary">
              Try this case yourself
              <Icon name="arrow-right" />
            </Link>
          </div>
        </Reveal>
      </section>

      <section className="section" aria-labelledby="pillars-h">
        <h2 id="pillars-h">How it helps</h2>
        <div className="grid grid-4">
          {pillars.map((p) => (
            <article key={p.t} className="card card-interactive">
              <span className="icon-tile" style={{ marginBottom: '0.9rem' }}>
                <Icon name={p.icon} />
              </span>
              <h3>{p.t}</h3>
              <p className="muted">{p.d}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section" aria-labelledby="how-h">
        <h2 id="how-h">Your investigation, step by step</h2>
        <ol className="grid grid-4" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
          {steps.map((s, i) => (
            <li key={s.t} style={{ margin: 0 }}>
              <Reveal className="card" >
                <p className="feature-num">STEP {i + 1}</p>
                <h3>{s.t}</h3>
                <p className="muted">{s.d}</p>
              </Reveal>
            </li>
          ))}
        </ol>
      </section>

      <section className="section" aria-labelledby="trust-h">
        <div className="card">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="shield-check" />
            </span>
            <h2 id="trust-h">Honest by design</h2>
          </div>
          <ul>
            <li>The score is an indicator, not a probability that something is a scam.</li>
            <li>Finding nothing does not prove a message is safe. We say so every time.</li>
            <li>We never open the links you submit, and we do not keep your content.</li>
            <li>Practice cases are fictional and clearly labelled.</li>
          </ul>
          <p>
            <Link to="/about">How we work</Link> · <Link to="/privacy">Privacy</Link>
          </p>
        </div>
      </section>
    </>
  );
}
