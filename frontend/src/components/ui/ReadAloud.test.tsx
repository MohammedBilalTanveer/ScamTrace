import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ReadAloud } from './ReadAloud';

const voice: SpeechSynthesisVoice = {
  voiceURI: 'en-US',
  name: 'English (US)',
  lang: 'en-US',
  localService: true,
  default: true,
};

class MockUtterance {
  text: string;
  lang = '';
  voice: SpeechSynthesisVoice | null = null;
  onend: ((this: SpeechSynthesisUtterance, ev: SpeechSynthesisEvent) => void) | null = null;
  onerror:
    | ((this: SpeechSynthesisUtterance, ev: SpeechSynthesisErrorEvent) => void)
    | null = null;

  constructor(text: string) {
    this.text = text;
  }
}

describe('ReadAloud', () => {
  it('only speaks after the user starts playback and provides pause and stop controls', async () => {
    const speech = {
      getVoices: vi.fn(() => [voice]),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      speak: vi.fn(),
      cancel: vi.fn(),
      pause: vi.fn(),
      resume: vi.fn(),
    };
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: speech });
    vi.stubGlobal('SpeechSynthesisUtterance', MockUtterance);
    const { unmount } = render(
      <ReadAloud text="Report summary" language="en" label="Read summary aloud" />,
    );

    expect(speech.speak).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Read summary aloud' }));
    expect(speech.speak).toHaveBeenCalledTimes(1);
    expect(speech.speak.mock.calls[0]?.[0]).toMatchObject({
      text: 'Report summary',
      lang: 'en',
      voice,
    });

    await userEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(speech.pause).toHaveBeenCalledOnce();
    await userEvent.click(screen.getByRole('button', { name: 'Resume' }));
    expect(speech.resume).toHaveBeenCalledOnce();
    await userEvent.click(screen.getByRole('button', { name: 'Stop reading' }));
    expect(speech.cancel).toHaveBeenCalled();

    unmount();
    vi.unstubAllGlobals();
    Reflect.deleteProperty(window, 'speechSynthesis');
  });

  it('does not offer playback when no matching language voice is installed', () => {
    Object.defineProperty(window, 'speechSynthesis', {
      configurable: true,
      value: {
        getVoices: () => [{ ...voice, lang: 'fr-FR' }],
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        cancel: vi.fn(),
      },
    });
    vi.stubGlobal('SpeechSynthesisUtterance', MockUtterance);
    render(<ReadAloud text="Report summary" language="en" label="Read summary aloud" />);
    expect(screen.getByRole('button', { name: 'Read summary aloud' })).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent(
      'No installed voice matches this text language.',
    );
    vi.unstubAllGlobals();
    Reflect.deleteProperty(window, 'speechSynthesis');
  });
});
