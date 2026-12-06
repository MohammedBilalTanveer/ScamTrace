import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { InvestigationForm } from './analysis/InvestigationForm';
import { InvestigationProvider } from './analysis/InvestigationContext';
import { DecoderLens } from './scam-decoder/DecoderLens';
import { FamilyRelay } from './family-relay/FamilyRelay';
import { SafetyCoach } from './safety-coach/SafetyCoach';
import { ScenePlayer } from './scam-scene/ScenePlayer';
import { api } from '../lib/api-client';
import { analyze } from '../lib/mocks';
import { ApiError } from '../lib/errors';
import { scenarios } from '../data/scenarios';
import type { Finding } from '../types/api';

const finding = (over: Partial<Finding> = {}): Finding => ({
  id: 'finding_001',
  category: 'upfront_payment',
  severity: 'high',
  confidence: 'high',
  title: 'Upfront payment requested',
  explanation: 'Legitimate employers do not charge fees.',
  evidence: { quote: 'pay a fee', start: 4, end: 13, source: 'user_text' },
  recommended_action: 'Do not pay.',
  source: 'rule_engine',
  ...over,
});

beforeEach(() => {
  // Backend is not available in unit tests: force the offline fallbacks.
  vi.spyOn(api, 'meta').mockRejectedValue(new Error('offline'));
  vi.spyOn(api, 'coachPlan').mockRejectedValue(new Error('offline'));
  vi.spyOn(api, 'familySummary').mockRejectedValue(new Error('offline'));
});
afterEach(() => vi.restoreAllMocks());

function renderForm(onDone: () => void) {
  return render(
    <MemoryRouter>
      <InvestigationProvider>
        <InvestigationForm onDone={onDone} />
      </InvestigationProvider>
    </MemoryRouter>,
  );
}

describe('DecoderLens', () => {
  it('highlights verified evidence and shows details on activation', async () => {
    render(<DecoderLens text="Now pay a fee today" findings={[finding()]} />);
    const marker = screen.getByRole('button', { name: /Evidence 1: pay a fee/ });
    await userEvent.click(marker);
    const panel = screen.getByRole('group', { name: /Evidence 1 details/ });
    expect(within(panel).getByText('Do not pay.')).toBeInTheDocument();
    expect(marker).toHaveAttribute('aria-pressed', 'true');
  });

  it('does not highlight evidence with wrong offsets but still lists the finding', () => {
    render(
      <DecoderLens
        text="Now pay a fee today"
        findings={[
          finding({ evidence: { quote: 'pay a fee', start: 0, end: 5, source: 'user_text' } }),
        ]}
      />,
    );
    expect(screen.queryByRole('button', { name: /Evidence 1: / })).toBeNull();
    expect(
      screen.getByRole('button', { name: /1\. Upfront payment requested/ }),
    ).toBeInTheDocument();
    expect(screen.getByText(/could not be highlighted/)).toBeInTheDocument();
  });

  it('renders hostile text as plain text, never HTML', () => {
    const evil = '<img src=x onerror=alert(1)><script>alert(2)</script>';
    const { container } = render(<DecoderLens text={evil} findings={[]} />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('script')).toBeNull();
    expect(container.textContent).toContain(evil);
  });
});

describe('InvestigationForm', () => {
  it('shows a validation error and sends nothing for empty input', async () => {
    const spy = vi.spyOn(api, 'analyzeText');
    renderForm(() => {});
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/paste some text/i);
    expect(spy).not.toHaveBeenCalled();
  });

  it('rejects malformed URLs safely without calling the API', async () => {
    const spy = vi.spyOn(api, 'analyzeUrl');
    renderForm(() => {});
    await userEvent.click(screen.getByRole('tab', { name: 'Link' }));
    await userEvent.type(screen.getByLabelText(/Paste the link/), 'javascript:alert(1)');
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/http/);
    expect(spy).not.toHaveBeenCalled();
  });

  it('submits valid text once and reports completion', async () => {
    const done = vi.fn();
    const result = await analyze('text', 'pay a registration fee now');
    const spy = vi.spyOn(api, 'analyzeText').mockResolvedValue(result);
    renderForm(done);
    await userEvent.type(screen.getByLabelText(/Paste the suspicious message/), 'hello there');
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));
    await vi.waitFor(() => expect(done).toHaveBeenCalled());
    expect(spy).toHaveBeenCalledTimes(1);
  });

  it('offers an explicit Try again after a retryable error, and not after a non-retryable one', async () => {
    const ok = await analyze('text', 'hello');
    const spy = vi
      .spyOn(api, 'analyzeText')
      .mockRejectedValueOnce(new ApiError('TIMEOUT', 'The analysis took too long.', true))
      .mockResolvedValueOnce(ok);
    const done = vi.fn();
    renderForm(done);
    await userEvent.type(screen.getByLabelText(/Paste the suspicious message/), 'hello there');
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));
    const retry = await screen.findByRole('button', { name: 'Try again' });
    expect(screen.getByRole('alert')).toHaveTextContent(/too long/);
    expect(
      screen.getByText(/Analysis failed\. You can use the Try again button/),
    ).toBeInTheDocument();
    await userEvent.click(retry);
    await vi.waitFor(() => expect(done).toHaveBeenCalled());
    expect(spy).toHaveBeenCalledTimes(2);

    spy.mockRejectedValueOnce(new ApiError('INVALID_INPUT', 'bad input', false));
    await userEvent.click(screen.getByRole('button', { name: 'Analyse' }));
    // The message is rendered from the error code in the UI language, not from server text.
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not be analysed/);
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
  });

  it('supports arrow-key navigation between input modes', async () => {
    renderForm(() => {});
    screen.getByRole('tab', { name: 'Message' }).focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Link' })).toHaveAttribute('aria-selected', 'true');
  });

  it('does not expose voice input when transcription is not configured', () => {
    renderForm(() => {});
    expect(screen.queryByRole('tab', { name: 'Voice' })).not.toBeInTheDocument();
  });
});

describe('FamilyRelay', () => {
  it('previews a summary with no raw links, phone numbers or codes', async () => {
    const result = await analyze('text', 'pay a registration fee now');
    result.secondary_categories = ['upfront_payment'];
    render(<FamilyRelay result={result} />);
    const box = screen.getByLabelText(/Preview/) as HTMLTextAreaElement;
    expect(box.value).not.toMatch(/https?:|@|\d{6}/);
    expect(box.value).toMatch(/Scam warning/);
  });
});

describe('SafetyCoach', () => {
  it('gives immediate provider-contact guidance for a shared OTP (offline fallback)', async () => {
    render(<SafetyCoach />);
    await userEvent.click(screen.getByLabelText(/shared an OTP/i));
    expect(
      await screen.findByText(/Contact your bank or the service immediately/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Never type an OTP/)).toBeInTheDocument();
  });
});

describe('ScenePlayer', () => {
  it('lets a learner find clues, recover from an unsafe choice and reach the debrief', async () => {
    const s = scenarios[0]!;
    render(
      <MemoryRouter>
        <ScenePlayer scenario={s} />
      </MemoryRouter>,
    );
    expect(screen.getByText('0 of 5 clues found')).toBeInTheDocument();
    await userEvent.click(screen.getAllByRole('button', { name: /possible clue/ })[0]!);
    expect(screen.getByText('1 of 5 clues found')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Pay the 499 fee/ }));
    expect(screen.getByText(/Risky choice/)).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Debrief' })).toBeNull();

    await userEvent.click(screen.getByRole('button', { name: 'Choose again' }));
    await userEvent.click(
      screen.getByRole('button', { name: /check the company through official sources/ }),
    );
    expect(screen.getByRole('heading', { name: 'Debrief' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Replay this case' })).toBeInTheDocument();
  });
});
