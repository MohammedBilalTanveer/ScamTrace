import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { App } from './app/App';
import { applyInitialLanguage } from './i18n';
import './styles/global.css';

function render() {
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <App />
      </BrowserRouter>
    </StrictMode>,
  );
}

// English is bundled; a saved Hindi/Kannada preference loads its (small, lazy) chunk first so
// there is no flash of English. Rendering proceeds even if that chunk fails.
void applyInitialLanguage().finally(render);
