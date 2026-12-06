import { useNavigate } from 'react-router-dom';
import { InvestigationForm } from '../features/analysis/InvestigationForm';

export function InvestigatePage() {
  const navigate = useNavigate();
  return (
    <div className="stack">
      <h1>Investigate something suspicious</h1>
      <p className="lead">
        Choose what you have, add it, and select Analyse. Nothing is sent until you do.
      </p>
      <InvestigationForm onDone={() => navigate('/report')} />
    </div>
  );
}
