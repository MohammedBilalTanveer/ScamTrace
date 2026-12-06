import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { api } from '../../lib/api-client';
import type { Transcription } from '../../types/api';
import { VoiceInput } from './VoiceInput';
import { useVoiceRecording } from './useVoiceRecording';

vi.mock('./useVoiceRecording', () => ({
  useVoiceRecording: vi.fn(),
}));

const recordedBlob = new Blob(['recorded audio'], { type: 'audio/webm;codecs=opus' });
const transcriptResult: Transcription = {
  request_id: 'transcription-test',
  transcription_status: 'completed',
  transcript: 'Please verify this message.',
  transcript_truncated: false,
  requested_language: 'auto',
  detected_language: 'en',
  language_source: 'detected_from_transcript',
  provider: 'openai',
  model: 'test-model',
  audio_format: 'webm',
  duration_seconds: 4,
  limitations: [],
};

beforeEach(() => {
  Object.defineProperty(URL, 'createObjectURL', {
    configurable: true,
    value: vi.fn(() => 'blob:recorded-audio'),
  });
  Object.defineProperty(URL, 'revokeObjectURL', {
    configurable: true,
    value: vi.fn(),
  });
  vi.mocked(useVoiceRecording).mockReturnValue({
    blob: recordedBlob,
    recording: false,
    starting: false,
    elapsedSeconds: 4,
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

describe('VoiceInput', () => {
  it('waits for explicit transcription, allows transcript edits, and analyses only on confirmation', async () => {
    const transcribe = vi.spyOn(api, 'transcribe').mockResolvedValue(transcriptResult);
    const onAnalyze = vi.fn().mockResolvedValue(true);
    render(
      <VoiceInput
        inputLanguage="auto"
        maxAudioBytes={8 * 1024 * 1024}
        maxSeconds={120}
        transcriptionDisclosure="Recording is sent to the configured provider after confirmation."
        analysisDisclosure={null}
        analysisBusy={false}
        onAnalyze={onAnalyze}
      />,
    );

    expect(transcribe).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Transcribe recording' }));
    const transcript = await screen.findByLabelText('Review and edit the transcript');
    expect(transcribe).toHaveBeenCalledWith(
      recordedBlob,
      'recording.webm',
      'auto',
      expect.any(AbortSignal),
    );
    expect(onAnalyze).not.toHaveBeenCalled();

    await userEvent.clear(transcript);
    await userEvent.type(transcript, 'Edited transcript');
    await userEvent.click(screen.getByRole('button', { name: 'Analyse reviewed transcript' }));
    expect(onAnalyze).toHaveBeenCalledWith('Edited transcript', 'auto');
  });
});
