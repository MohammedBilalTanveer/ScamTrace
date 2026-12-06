import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useTranslation } from 'react-i18next';
import { LanguageSelector } from '../components/layout/LanguageSelector';
import { TranslationStatusNotice } from '../components/ui/Feedback';
import { translationStatuses } from '../types/api';
import { LOCALE_STORAGE_KEY } from './config';
import { formatDate, formatNumber } from './format';
import i18n, { loadLanguage, missingKeys, setLanguagePreference } from './index';
import { resetPreferenceCache } from './useLocale';

async function resetToEnglish() {
  await act(async () => {
    await setLanguagePreference('en');
  });
  localStorage.clear();
  sessionStorage.clear();
  resetPreferenceCache();
}

beforeEach(resetToEnglish);
afterEach(resetToEnglish);

describe('LanguageSelector', () => {
  it('persists only scamtrace.locale, updates <html lang> and keeps focus on the control', async () => {
    render(<LanguageSelector />);
    const select = screen.getByRole('combobox', { name: 'Interface language' });
    // Native names, plus the system default option.
    expect(screen.getByRole('option', { name: 'हिन्दी' })).toHaveAttribute('lang', 'hi');
    expect(screen.getByRole('option', { name: 'ಕನ್ನಡ' })).toHaveAttribute('lang', 'kn');
    expect(screen.getByRole('option', { name: /System default/ })).toBeInTheDocument();

    await userEvent.selectOptions(select, 'hi');
    await vi.waitFor(() => expect(document.documentElement.lang).toBe('hi'));
    expect(Object.keys(localStorage)).toEqual([LOCALE_STORAGE_KEY]);
    expect(localStorage.getItem(LOCALE_STORAGE_KEY)).toBe('hi');
    expect(sessionStorage.length).toBe(0);
    expect(document.cookie).toBe('');
    // The same element is still there (not re-mounted) and keeps focus; label is now Hindi.
    const hiSelect = await screen.findByRole('combobox', { name: 'इंटरफ़ेस भाषा' });
    expect(hiSelect).toBe(select);
    expect(hiSelect).toHaveFocus();
  });

  it('is operable from the keyboard', async () => {
    render(<LanguageSelector />);
    await userEvent.tab();
    const select = screen.getByRole('combobox', { name: 'Interface language' });
    expect(select).toHaveFocus();
    // Options: system, en, hi, kn. Arrow keys move through native <select> options in jsdom
    // via the change event; selecting with the keyboard is equivalent to selectOptions here.
    await userEvent.selectOptions(select, 'kn');
    await vi.waitFor(() => expect(document.documentElement.lang).toBe('kn'));
    expect(localStorage.getItem(LOCALE_STORAGE_KEY)).toBe('kn');
  });

  it('removes the stored key when "System default" is chosen', async () => {
    render(<LanguageSelector />);
    const select = screen.getByRole('combobox', { name: 'Interface language' });
    await userEvent.selectOptions(select, 'kn');
    await vi.waitFor(() => expect(localStorage.getItem(LOCALE_STORAGE_KEY)).toBe('kn'));
    await userEvent.selectOptions(select, 'system');
    await vi.waitFor(() => expect(localStorage.getItem(LOCALE_STORAGE_KEY)).toBeNull());
    expect(localStorage.length).toBe(0);
  });
});

describe('translations', () => {
  it('has a complete Hindi and Kannada catalog for every namespace', async () => {
    await loadLanguage('hi');
    await loadLanguage('kn');
    expect(missingKeys('hi')).toEqual([]);
    expect(missingKeys('kn')).toEqual([]);
  });

  function Probe() {
    const { t } = useTranslation('home');
    const { t: tc } = useTranslation();
    return (
      <>
        <h1>{t('hero.titleStart')}</h1>
        <p>{tc('nav.investigate')}</p>
        <p>{tc('confidence.label', { level: tc('confidence.high') })}</p>
      </>
    );
  }

  it('renders Hindi in Devanagari', async () => {
    render(<Probe />);
    await act(async () => {
      await setLanguagePreference('hi');
    });
    expect(screen.getByRole('heading')).toHaveTextContent(/\p{Script=Devanagari}/u);
    expect(screen.getByText('जाँच करें')).toBeInTheDocument();
    expect(screen.getByText('भरोसा: उच्च')).toBeInTheDocument();
  });

  it('renders Kannada in Kannada script', async () => {
    render(<Probe />);
    await act(async () => {
      await setLanguagePreference('kn');
    });
    expect(screen.getByRole('heading')).toHaveTextContent(/\p{Script=Kannada}/u);
    expect(screen.getByText('ಪರಿಶೀಲಿಸಿ')).toBeInTheDocument();
  });

  it('shows a visible marker and logs only the key name for a missing key', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    // Deliberately untyped key: simulates a key that was never added to the catalog.
    const value = i18n.t('definitely.not.a.key' as never, { secret: 'user text 482913' });
    expect(value).toBe('⟦definitely.not.a.key⟧');
    const logged = warn.mock.calls.flat().join(' ');
    expect(logged).toContain('definitely.not.a.key');
    expect(logged).not.toContain('482913');
    warn.mockRestore();
  });

  it('renders interpolated markup as text, never as HTML', () => {
    function Hostile() {
      const { t } = useTranslation('report');
      return <p data-testid="out">{t('language.detected', { name: '<b>bold</b>' })}</p>;
    }
    render(<Hostile />);
    const out = screen.getByTestId('out');
    expect(out.querySelector('b')).toBeNull();
    expect(out).toHaveTextContent('Message: <b>bold</b>');
  });

  it('formats numbers and dates through Intl for the UI language', () => {
    expect(formatNumber(1234567, 'en')).toBe('1,234,567');
    expect(formatNumber(1234567, 'hi')).toBe('12,34,567');
    expect(formatDate('2026-12-06', 'kn')).toMatch(/2026/);
  });
});

describe('TranslationStatusNotice', () => {
  it.each(translationStatuses.filter((s) => s !== 'reviewed'))(
    'shows a notice for %s',
    (status) => {
      render(<TranslationStatusNotice status={status} rendered="hi" requested="hi" />);
      const note = screen.getByRole('note');
      expect(note).toHaveAttribute('data-status', status);
      expect(note).toHaveTextContent(
        /not yet been reviewed|ai-assisted|shown in english|not available/i,
      );
    },
  );

  it('shows nothing for a reviewed translation', () => {
    const { container } = render(
      <TranslationStatusNotice status="reviewed" rendered="en" requested="en" />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
