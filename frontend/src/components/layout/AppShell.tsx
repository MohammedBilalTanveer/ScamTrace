import { useEffect, useRef } from 'react';
import { NavLink, Link, Outlet, useLocation } from 'react-router-dom';

const links = [
  { to: '/investigate', label: 'Investigate' },
  { to: '/scenes', label: 'ScamScene' },
  { to: '/coach', label: 'Safety Coach' },
  { to: '/lab', label: 'Awareness Lab' },
  { to: '/radar', label: 'Scam Radar' },
];

function Logo() {
  return (
    <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <circle cx="15" cy="15" r="8" fill="none" stroke="currentColor" strokeWidth="3" />
      <path d="M21 21l7 7" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

export function AppShell() {
  const { pathname } = useLocation();

  // Move focus to the page heading on in-app navigation so keyboard and screen-reader users
  // land at the start of the new content. Not on first load: the skip link and primary nav
  // must stay the first tab stops. Comparing paths (not a mount flag) is StrictMode-safe.
  const lastPath = useRef(pathname);
  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    const heading = document.querySelector<HTMLElement>('main h1');
    if (heading) {
      heading.setAttribute('tabindex', '-1');
      heading.focus({ preventScroll: false });
    }
  }, [pathname]);

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <header className="site-header">
        <div className="container">
          <Link to="/" className="brand" aria-label="SCAMTRACE home">
            <Logo />
            <span>SCAMTRACE</span>
          </Link>
          <nav className="nav" aria-label="Primary">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to}>
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main id="main">
        <div className="container">
          <Outlet />
        </div>
      </main>
      <footer className="site-footer">
        <div className="container">
          <nav className="footer-links" aria-label="Footer">
            <Link to="/about">About &amp; method</Link>
            <Link to="/privacy">Privacy</Link>
            <Link to="/accessibility">Accessibility</Link>
          </nav>
          <p>
            SCAMTRACE gives indicators and guidance, not certainty. If you are in immediate danger
            or have lost money, contact your bank and your local official reporting service.
          </p>
        </div>
      </footer>
    </>
  );
}
