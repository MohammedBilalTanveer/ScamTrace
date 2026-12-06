import { useEffect, useRef, useState } from 'react';
import { NavLink, Link, Outlet, useLocation } from 'react-router-dom';
import { Icon, type IconName } from '../ui/Icon';

const links: { to: string; label: string; icon: IconName }[] = [
  { to: '/investigate', label: 'Investigate', icon: 'search' },
  { to: '/scenes', label: 'ScamScene', icon: 'folder' },
  { to: '/coach', label: 'Safety Coach', icon: 'heart' },
  { to: '/lab', label: 'Awareness Lab', icon: 'lightbulb' },
  { to: '/radar', label: 'Scam Radar', icon: 'radar' },
];

export function AppShell() {
  const { pathname } = useLocation();
  const [scrolled, setScrolled] = useState(false);
  const [showTop, setShowTop] = useState(false);

  // Header shadow and back-to-top visibility (passive listener, state only flips at thresholds).
  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 6);
      setShowTop(window.scrollY > 700);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // On in-app route changes: restore scroll to the top and move focus to the page heading so
  // keyboard and screen-reader users land at the start of the new content. Not on first load:
  // the skip link and primary nav must stay the first tab stops. Comparing paths (not a mount
  // flag) is StrictMode-safe.
  const lastPath = useRef(pathname);
  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    const heading = document.querySelector<HTMLElement>('main h1');
    if (heading) {
      heading.setAttribute('tabindex', '-1');
      heading.focus({ preventScroll: true });
    }
  }, [pathname]);

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <header className="site-header" data-scrolled={scrolled}>
        <div className="container">
          <Link to="/" className="brand" aria-label="SCAMTRACE home">
            <span className="brand-mark">
              <Icon name="search" />
            </span>
            <span>SCAMTRACE</span>
          </Link>
          <nav className="nav" aria-label="Primary">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to}>
                <Icon name={l.icon} />
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main id="main">
        <Outlet />
      </main>
      <footer className="site-footer">
        <div className="container footer-grid">
          <div>
            <p className="brand" style={{ marginBottom: '0.4rem' }}>
              <span className="brand-mark">
                <Icon name="shield-check" />
              </span>
              <span>SCAMTRACE</span>
            </p>
            <p className="muted" style={{ maxWidth: '44ch' }}>
              Don&apos;t just detect scams. Outsmart them.
            </p>
            <p style={{ maxWidth: '48ch' }}>
              SCAMTRACE gives indicators and guidance, not certainty. If you are in immediate danger
              or have lost money, contact your bank and your local official reporting service.
            </p>
          </div>
          <div className="footer-col">
            <h2>Explore</h2>
            <ul>
              {links.map((l) => (
                <li key={l.to}>
                  <Link to={l.to}>{l.label}</Link>
                </li>
              ))}
            </ul>
          </div>
          <nav className="footer-col" aria-label="Footer">
            <h2>About</h2>
            <ul>
              <li>
                <Link to="/about">About &amp; method</Link>
              </li>
              <li>
                <Link to="/privacy">Privacy</Link>
              </li>
              <li>
                <Link to="/accessibility">Accessibility</Link>
              </li>
            </ul>
          </nav>
        </div>
      </footer>
      {showTop && (
        <button
          type="button"
          className="to-top"
          aria-label="Back to top"
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
        >
          <Icon name="arrow-up" />
        </button>
      )}
    </>
  );
}
