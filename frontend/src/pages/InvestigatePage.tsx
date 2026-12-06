import { useNavigate } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { Body, PageHead } from '../components/ui/Widgets';
import { InvestigationForm } from '../features/analysis/InvestigationForm';

export function InvestigatePage() {
  const navigate = useNavigate();
  return (
    <>
      <PageHead eyebrow="Investigate" title="Investigate something suspicious">
        Choose what you have, add it, and select Analyse. Nothing is sent until you do.
      </PageHead>
      <Body>
        <div className="invest-layout">
          <div className="card card-hi">
            <InvestigationForm onDone={() => navigate('/report')} />
          </div>
          <aside className="stack" aria-label="Tips">
            <div className="block">
              <div className="card-head">
                <span className="icon-tile">
                  <Icon name="lightbulb" />
                </span>
                <h2 style={{ fontSize: '1.15rem' }}>For the best result</h2>
              </div>
              <ul>
                <li>Include the whole message, including the sender line if you have it.</li>
                <li>For emails, headers help us see who really sent it.</li>
                <li>For a screenshot, make sure all the text is readable.</li>
              </ul>
            </div>
            <div className="block">
              <div className="card-head">
                <span className="icon-tile amber">
                  <Icon name="shield-check" />
                </span>
                <h2 style={{ fontSize: '1.15rem' }}>We never open links</h2>
              </div>
              <p className="muted">
                A link is examined as text: its structure and, if enabled, its reputation. Your
                device never visits it through us.
              </p>
            </div>
          </aside>
        </div>
      </Body>
    </>
  );
}
