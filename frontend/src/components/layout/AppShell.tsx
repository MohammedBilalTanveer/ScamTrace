import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { NavLink, Link, Outlet, useLocation } from 'react-router-dom';
import { reviewedUiLanguages } from '../../i18n/config';
import { useUiLanguage } from '../../i18n/useLocale';
import { Icon, type IconName } from '../ui/Icon';
import { BackendWakeCard } from './BackendWakeCard';
import { LanguageSelector } from './LanguageSelector';
import { MobileMenu } from './MobileMenu';

type NavKey = 'investigate' | 'scenes' | 'coach' | 'lab' | 'radar';
const links: { to: string; key: NavKey; icon: IconName }[] = [
  { to: '/investigate', key: 'investigate', icon: 'search' },
  { to: '/scenes', key: 'scenes', icon: 'folder' },
  { to: '/coach', key: 'coach', icon: 'heart' },
  { to: '/lab', key: 'lab', icon: 'lightbulb' },
  { to: '/radar', key: 'radar', icon: 'radar' },
];

/** Visible on every page whenever the UI language is an AI-drafted, unreviewed translation. */
function TranslationNotice() {
  const { t } = useTranslation();
  const lng = useUiLanguage();
  if (reviewedUiLanguages.includes(lng)) return null;
  return (
    <p className="translation-banner" role="note">
      <Icon name="info" />
      {t('language.unreviewed')}
    </p>
  );
}

export function AppShell() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const [scrolled, setScrolled] = useState(false);
  const [showTop, setShowTop] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeMenu = useCallback(() => setMenuOpen(false), []);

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

  // On in-app route changes: close the menu, restore scroll to the top and move focus to the
  // page heading so keyboard and screen-reader users land at the start of the new content.
  // Not on first load: the skip link and primary nav must stay the first tab stops. Comparing
  // paths (not a mount flag) is StrictMode-safe.
  const lastPath = useRef(pathname);
  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    setMenuOpen(false);
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    // Wait a frame so the menu's focus-return runs first and the heading wins.
    requestAnimationFrame(() => {
      const heading = document.querySelector<HTMLElement>('main h1');
      if (heading) {
        heading.setAttribute('tabindex', '-1');
        heading.focus({ preventScroll: true });
      }
    });
  }, [pathname]);

  const navItems = links.map((l) => (
    <NavLink key={l.to} to={l.to}>
      <Icon name={l.icon} />
      {t(`nav.${l.key}`)}
    </NavLink>
  ));

  return (
    <>
      <a className="skip-link" href="#main">
        {t('skipLink')}
      </a>
      <header className="site-header" data-scrolled={scrolled}>
        <div className="container header-bar">
          <Link to="/" className="brand" aria-label={t('brand.home')}>
            <span className="brand-mark">
              <Icon name="search" />
            </span>
            <span>SCAMTRACE</span>
          </Link>
          <nav className="nav" aria-label={t('nav.primary')}>
            {navItems}
          </nav>
          <div className="header-actions">
            <div className="header-lang">
              <LanguageSelector compact />
            </div>
            <Link to="/investigate" className="btn btn-primary btn-sm header-cta">
              {t('nav.startInvestigation')}
            </Link>
            <button
              ref={menuButton}
              type="button"
              className="btn btn-secondary btn-icon menu-button"
              aria-label={t('nav.openMenu')}
              aria-expanded={menuOpen}
              aria-controls="mobile-menu"
              onClick={() => setMenuOpen(true)}
            >
              <Icon name="list" />
            </button>
          </div>
        </div>
        <TranslationNotice />
      </header>
      <MobileMenu open={menuOpen} onClose={closeMenu} returnFocusRef={menuButton}>
        <nav className="menu-nav" aria-label={t('nav.primary')}>
          {navItems}
        </nav>
        <LanguageSelector />
        <Link to="/investigate" className="btn btn-primary">
          <Icon name="search" />
          {t('nav.startInvestigation')}
        </Link>
      </MobileMenu>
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
            <p className="muted">{t('brand.tagline')}</p>
            <p>{t('footer.disclaimer')}</p>
            <p className="hint">{t('footer.privacyLine')}</p>
          </div>
          <nav className="footer-col" aria-labelledby="footer-explore-h">
            <h2 id="footer-explore-h">{t('footer.explore')}</h2>
            <ul>
              {links.map((l) => (
                <li key={l.to}>
                  <Link to={l.to}>{t(`nav.${l.key}`)}</Link>
                </li>
              ))}
            </ul>
          </nav>
          <nav className="footer-col" aria-labelledby="footer-about-h">
            <h2 id="footer-about-h">{t('footer.about')}</h2>
            <ul>
              <li>
                <Link to="/about">{t('footer.aboutMethod')}</Link>
              </li>
              <li>
                <Link to="/privacy">{t('footer.privacy')}</Link>
              </li>
              <li>
                <Link to="/accessibility">{t('footer.accessibility')}</Link>
              </li>
            </ul>
          </nav>
        </div>
      </footer>
      <BackendWakeCard />
      {showTop && (
        <button
          type="button"
          className="to-top"
          aria-label={t('nav.backToTop')}
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
        >
          <Icon name="arrow-up" />
        </button>
      )}
    </>
  );
}
