import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { InvestigationForm } from './InvestigationForm';
import { InvestigationProvider } from './InvestigationContext';
import { api } from '../../lib/api-client';
import { analyze, meta as mockMeta } from '../../lib/mocks';
import type { Transcription } from '../../types/api';
import { useVoiceRecording } from '../voice/useVoiceRecording';

vi.mock('../voice/useVoiceRecording', () => ({
  useVoiceRecording: vi.fn(),
}));

const audio = new Blob(['recording'], { type: 'audio/webm;codecs=opus' });
const transcript: Transcription = {
  request_id: 'voice-flow',
  transcription_status: 'completed',
  transcript: 'Unreviewed words',
  transcript_truncated: false,
  requested_language: 'auto',
  detected_language: 'en',
  language_source: 'detected_from_transcript',
  provider: 'openai',
  model: 'test-model',
  audio_format: 'webm',
  duration_seconds: 3,
  limitations: [],
};

beforeEach(() => {
  Object.defineProperty(URL, 'createObjectURL', {
    configurable: true,
    value: vi.fn(() => 'blob:voice-flow'),
  });
  Object.defineProperty(URL, 'revokeObjectURL', {
    configurable: true,
    value: vi.fn(),
  });
  vi.mocked(useVoiceRecording).mockReturnValue({
    blob: audio,
    recording: false,
    starting: false,
    elapsedSeconds: 3,
    error: null,
    start: vi.fn(),
    stop: vi.fn(),
    discard: vi.fn(),
  });
});

afterEach(() => {
  cleanup();
  Reflect.deleteProperty(URL, 'createObjectURL');
  Reflect.deleteProperty(URL, 'revokeObjectURL');
  vi.restoreAllMocks();
});

it('analyses only the edited transcript and tags it as voice-derived', async () => {
  const configuredMeta = await mockMeta();
  configuredMeta.input_modes.push('voice');
  configuredMeta.features.voice_transcription = true;
  configuredMeta.limits.max_audio_bytes = 8 * 1024 * 1024;
  configuredMeta.limits.max_audio_seconds = 120;
  configuredMeta.privacy.transcription_disclosure = 'Recording is sent to the configured provider.';
  vi.spyOn(api, 'meta').mockResolvedValue(configuredMeta);
  const transcriptionSpy = vi.spyOn(api, 'transcribe').mockResolvedValue(transcript);
  const result = await analyze('text', 'edited transcript');
  const analysisSpy = vi.spyOn(api, 'analyzeText').mockResolvedValue(result);
  const onDone = vi.fn();

  render(
    <MemoryRouter>
      <InvestigationProvider>
        <InvestigationForm onDone={onDone} />
      </InvestigationProvider>
    </MemoryRouter>,
  );
  await userEvent.click(await screen.findByRole('tab', { name: 'Voice' }));
  await userEvent.click(screen.getByRole('button', { name: 'Transcribe recording' }));
  const textBox = await screen.findByLabelText('Review and edit the transcript');
  await userEvent.clear(textBox);
  await userEvent.type(textBox, 'edited transcript');
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Input language' }), 'hi');
  expect(analysisSpy).not.toHaveBeenCalled();

  await userEvent.click(screen.getByRole('button', { name: 'Analyse reviewed transcript' }));
  await vi.waitFor(() => expect(onDone).toHaveBeenCalledOnce());
  expect(transcriptionSpy).toHaveBeenCalledOnce();
  expect(analysisSpy).toHaveBeenCalledWith(
    'edited transcript',
    expect.any(AbortSignal),
    {
      input_language: 'auto',
      response_language: 'en',
      input_source: 'voice_transcript',
    },
  );
});
