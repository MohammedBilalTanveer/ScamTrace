import { Link } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { RiskGauge } from '../components/ui/RiskGauge';
import { Band, Reveal } from '../components/ui/Widgets';

const pillars: { t: string; d: string; icon: IconName }[] = [
  {
    t: 'Detect',
    d: 'Rule checks, link analysis and contextual AI look for known scam tactics.',
    icon: 'search',
  },
  {
    t: 'Explain',
    d: 'See the exact words and signals behind every finding, not just a score.',
    icon: 'eye',
  },
  {
    t: 'Protect',
    d: 'Get clear next steps for what to do, and what to do if you already acted.',
    icon: 'shield-check',
  },
  {
    t: 'Educate',
    d: 'Practise on safe, fictional cases until the warning signs feel familiar.',
    icon: 'lightbulb',
  },
];

const steps: { t: string; d: string; icon: IconName }[] = [
  {
    t: 'Bring it in',
    d: 'Paste a message, link or email, or upload a screenshot.',
    icon: 'upload',
  },
  {
    t: 'Inspect the evidence',
    d: 'Open the Decoder Lens to see the exact words behind each flag.',
    icon: 'eye',
  },
  {
    t: 'Trace the playbook',
    d: 'Scam DNA shows the likely sequence from lure to impact.',
    icon: 'target',
  },
  {
    t: 'Act safely',
    d: 'Get a short plan, and share a privacy-safe warning with family.',
    icon: 'users',
  },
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
          Your KYC has expired. <span className="hl">Your account will be blocked today.</span>{' '}
          Update now at <span className="hl">northfield-kyc-update.example</span>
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

function AppWindow() {
  return (
    <div className="app-window" aria-hidden="true">
      <div className="aw-bar">
        <i />
        <i />
        <i />
        <span>Investigation report · fictional sample</span>
      </div>
      <div className="aw-body">
        <div>
          <p className="aw-msg">
            &ldquo;Your account will be blocked today. Update at{' '}
            <span className="marker-sample">northfield-kyc-update.example</span> and enter the OTP
            we send.&rdquo;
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
          </div>
        </div>
        <RiskGauge score={86} />
      </div>
    </div>
  );
}

const honest = [
  'The score is an indicator, not a probability that something is a scam.',
  'Finding nothing does not prove a message is safe. We say so every time.',
  'We never open the links you submit, and we do not keep your content.',
  'Practice cases are fictional and clearly labelled.',
];

export function HomePage() {
  return (
    <>
      <section className="hero-band" aria-labelledby="home-h">
        <div className="container hero-grid">
          <div>
            <p className="eyebrow">SCAMTRACE</p>
            <h1 id="home-h">
              Would you recognise a scam <span className="grad">before it&apos;s too late?</span>
            </h1>
            <p className="lead">
              Investigate suspicious messages, links, offers and emails. Understand the evidence.
              Learn exactly what to do next.{' '}
              <strong>Don&apos;t just detect scams. Outsmart them.</strong>
            </p>
            <div className="btn-row">
              <Link to="/investigate" className="btn btn-primary">
                <Icon name="search" />I have something suspicious
              </Link>
              <Link to="/scenes" className="btn btn-secondary">
                <Icon name="target" />I want to test my skills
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
        </div>
      </section>

      <Band aria-labelledby="pillars-h">
        <div className="band-head center">
          <h2 id="pillars-h">How it helps</h2>
          <p className="lead">From a worrying message to a clear next step, in four moves.</p>
        </div>
        <ul className="features">
          {pillars.map((p) => (
            <li key={p.t} className="feature">
              <span className="icon-tile">
                <Icon name={p.icon} />
              </span>
              <h3>{p.t}</h3>
              <p>{p.d}</p>
            </li>
          ))}
        </ul>
      </Band>

      <Band tone="tint" aria-labelledby="preview-h">
        <div className="split">
          <div>
            <p className="eyebrow">See it work</p>
            <h2 id="preview-h" style={{ fontSize: 'clamp(1.9rem, 4vw, 2.7rem)' }}>
              A taste of the investigation
            </h2>
            <p className="lead">
              SCAMTRACE would flag a threat, a lookalike address and a request for a code, show each
              one in the text, and explain the safer step.
            </p>
            <Link to="/scenes/account-suspension-alert" className="btn btn-secondary">
              Try this case yourself
              <Icon name="arrow-right" />
            </Link>
          </div>
          <Reveal>
            <AppWindow />
          </Reveal>
        </div>
      </Band>

      <Band aria-labelledby="how-h">
        <div className="band-head">
          <h2 id="how-h">Your investigation, step by step</h2>
        </div>
        <ol className="hsteps">
          {steps.map((s, i) => (
            <li key={s.t}>
              <span className="num" aria-hidden="true">
                {i + 1}
              </span>
              <h3>
                <span className="sr-only">Step {i + 1}: </span>
                {s.t}
              </h3>
              <p>{s.d}</p>
            </li>
          ))}
        </ol>
      </Band>

      <Band tone="teal" aria-labelledby="trust-h">
        <div className="split split--even">
          <div>
            <p className="eyebrow">Trust</p>
            <h2 id="trust-h" style={{ fontSize: 'clamp(1.9rem, 4vw, 2.7rem)' }}>
              Honest by design
            </h2>
            <p className="lead">
              <Link to="/about">How we work</Link> · <Link to="/privacy">Privacy</Link>
            </p>
          </div>
          <ul className="checks">
            {honest.map((h) => (
              <li key={h}>
                <Icon name="check" />
                <span>{h}</span>
              </li>
            ))}
          </ul>
        </div>
      </Band>

      <Band tone="cta" aria-labelledby="cta-h">
        <h2 id="cta-h">Got a message that feels off?</h2>
        <p>Check it in under a minute. Nothing is stored, and no link is ever opened.</p>
        <div className="btn-row">
          <Link to="/investigate" className="btn btn-primary">
            <Icon name="search" />
            Start an investigation
          </Link>
          <Link to="/scenes" className="btn btn-ghost-light">
            Practise on a case
          </Link>
        </div>
      </Band>
    </>
  );
}
