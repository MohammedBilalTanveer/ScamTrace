import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { App } from './App';
import { api } from '../lib/api-client';
import { analyze } from '../lib/mocks';

const CANARY = 'CANARY-7Q2 pay a refundable registration fee of 499, OTP 482913';

function renderApp(path = '/') {
  return render(
    <MemoryRouter
      initialEntries={[path]}
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <App />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  vi.spyOn(api, 'meta').mockRejectedValue(new Error('offline'));
});
afterEach(() => vi.restoreAllMocks());

describe('investigation flow', () => {
  it('sends the chosen input and report languages, and leaves nothing in browser storage', async () => {
    const result = await analyze('text', CANARY, { response_language: 'kn' });
    const spy = vi.spyOn(api, 'analyzeText').mockResolvedValue(result);
    const log = vi.spyOn(console, 'log');
    renderApp('/investigate');

    const input = await screen.findByRole('combobox', { name: 'Input language' });
    const report = screen.getByRole('combobox', { name: 'Report language' });
    expect(input).toHaveValue('auto');
    expect(report).toHaveValue('en');
    await userEvent.selectOptions(input, 'hi');
    await userEvent.selectOptions(report, 'kn');
    await userEvent.type(screen.getByLabelText(/Paste the suspicious message/), CANARY);
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));

    expect(
      await screen.findByRole('heading', { name: 'Investigation report' }),
    ).toBeInTheDocument();
    expect(spy).toHaveBeenCalledTimes(1);
    expect(spy.mock.calls[0]![2]).toEqual({ input_language: 'hi', response_language: 'kn' });

    const dump = JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage });
    expect(dump).not.toContain('CANARY');
    expect(dump).not.toContain('482913');
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(window.location.href).not.toContain('CANARY');
    expect(log.mock.calls.flat().join(' ')).not.toContain('CANARY');
  });
});

describe('home', () => {
  it('opens the sample preview and the full sample report without any network call', async () => {
    const fetchSpy = vi.fn(() => Promise.reject(new Error('no network in this test')));
    vi.stubGlobal('fetch', fetchSpy);
    const analyzeSpy = vi.spyOn(api, 'analyzeText');
    renderApp('/');
    // Interactive preview: switch sample and select a highlighted phrase.
    await userEvent.click(screen.getByRole('button', { name: /Job offer/ }));
    const preview = screen.getByRole('group', { name: 'Investigation preview' });
    const marker = within(preview).getAllByRole('button', { pressed: false })[0]!;
    await userEvent.click(marker);
    await userEvent.click(screen.getByRole('button', { name: /Try a sample case/ }));
    expect(await screen.findByText(/Fictional sample report/)).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(analyzeSpy).not.toHaveBeenCalled();
    vi.unstubAllGlobals();
  });
});

describe('mobile menu', () => {
  it('traps focus, closes with Escape and returns focus to the menu button', async () => {
    renderApp('/');
    const button = screen.getByRole('button', { name: 'Open menu' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(button);
    const dialog = await screen.findByRole('dialog', { name: 'Menu' });
    expect(button).toHaveAttribute('aria-expanded', 'true');
    const close = within(dialog).getByRole('button', { name: 'Close menu' });
    expect(dialog.contains(document.activeElement)).toBe(true);

    // Tab through more stops than the dialog has: focus never leaves it.
    for (let i = 0; i < 20; i += 1) {
      await userEvent.tab();
      expect(dialog.contains(document.activeElement)).toBe(true);
    }
    await userEvent.tab({ shift: true });
    expect(dialog.contains(document.activeElement)).toBe(true);
    expect(close).toBeInTheDocument();

    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(button).toHaveFocus();
    expect(button).toHaveAttribute('aria-expanded', 'false');
  });
});
