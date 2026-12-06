import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Icon } from '../../components/ui/Icon';
import { api } from '../../lib/api-client';
import { errorKey } from '../../lib/errors';
import { formatMegabytes } from '../../i18n/format';
import { langTag, nativeLanguageNames } from '../../i18n/config';
import { useUiLanguage } from '../../i18n/useLocale';
import type { InputLanguage, Transcription } from '../../types/api';
import { audioExtension } from './audioMime';
import { useVoiceRecording, type RecordingError } from './useVoiceRecording';
import './voice.css';

const recordingErrorKeys = {
  insecure: 'voice.errors.insecure',
  unsupported: 'voice.errors.unsupported',
  unsupportedMime: 'voice.errors.unsupportedMime',
  permission: 'voice.errors.permission',
  noDevice: 'voice.errors.noDevice',
  deviceBusy: 'voice.errors.deviceBusy',
  recordingFailed: 'voice.errors.recordingFailed',
  fileTooLarge: 'voice.errors.fileTooLarge',
  durationLimit: 'voice.errors.durationLimit',
  tooShort: 'voice.errors.tooShort',
} as const satisfies Record<RecordingError, string>;

interface VoiceInputProps {
  inputLanguage: InputLanguage;
  maxAudioBytes: number;
  maxSeconds: number;
  transcriptionDisclosure: string | null;
  analysisDisclosure: string | null;
  analysisBusy: boolean;
  onAnalyze: (transcript: string, inputLanguage: InputLanguage) => Promise<boolean>;
}

function elapsed(seconds: number): string {
  return `${Math.floor(seconds / 60)
    .toString()
    .padStart(2, '0')}:${(seconds % 60).toString().padStart(2, '0')}`;
}

export function VoiceInput({
  inputLanguage,
  maxAudioBytes,
  maxSeconds,
  transcriptionDisclosure,
  analysisDisclosure,
  analysisBusy,
  onAnalyze,
}: VoiceInputProps) {
  const { t } = useTranslation('investigate');
  const { t: tc } = useTranslation();
  const ui = useUiLanguage();
  const { blob, recording, starting, elapsedSeconds, error, start, stop, discard } =
    useVoiceRecording(maxSeconds, maxAudioBytes);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [transcription, setTranscription] = useState<Transcription | null>(null);
  const [transcript, setTranscript] = useState('');
  const [transcribing, setTranscribing] = useState(false);
  const [transcribeError, setTranscribeError] = useState<{
    code: string;
    retryable: boolean;
  } | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!blob) {
      setAudioUrl(null);
      return;
    }
    const url = URL.createObjectURL(blob);
    setAudioUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [blob]);

  useEffect(
    () => () => {
      controllerRef.current?.abort();
    },
    [],
  );

  async function beginRecording() {
    setTranscription(null);
    setTranscript('');
    setTranscribeError(null);
    await start();
  }

  function discardRecording() {
    controllerRef.current?.abort();
    setTranscribing(false);
    setTranscription(null);
    setTranscript('');
    setTranscribeError(null);
    discard();
  }

  async function requestTranscription() {
    if (!blob || transcribing) return;
    const controller = new AbortController();
    controllerRef.current = controller;
    setTranscribing(true);
    setTranscribeError(null);
    try {
      const result = await api.transcribe(
        blob,
        `recording.${audioExtension(blob.type)}`,
        inputLanguage,
        controller.signal,
      );
      if (controller.signal.aborted) return;
      setTranscription(result);
      setTranscript(result.transcript);
    } catch (reason) {
      if (controller.signal.aborted) return;
      const code = typeof reason === 'object' && reason && 'code' in reason
        ? String(reason.code)
        : 'INTERNAL_ERROR';
      const retryable = typeof reason === 'object' && reason && 'retryable' in reason
        ? Boolean(reason.retryable)
        : true;
      setTranscribeError({ code, retryable });
    } finally {
      if (controllerRef.current === controller) {
        controllerRef.current = null;
        setTranscribing(false);
      }
    }
  }

  function cancelTranscription() {
    controllerRef.current?.abort();
    controllerRef.current = null;
    setTranscribing(false);
  }

  async function analyzeTranscript() {
    if (!transcript.trim() || analysisBusy) return;
    await onAnalyze(transcript, transcription?.requested_language ?? inputLanguage);
  }

  return (
    <section className="voice-workflow" aria-labelledby="voice-title">
      <h2 id="voice-title">{t('voice.title')}</h2>
      <p className="muted">{t('voice.intro', { seconds: maxSeconds })}</p>
      <p className="notice warn voice-warning">{t('voice.noSecrets')}</p>
      {transcriptionDisclosure && (
        <p className="notice voice-disclosure">{transcriptionDisclosure}</p>
      )}
      {!transcriptionDisclosure && (
        <p className="notice">{t('voice.providerDisclosureFallback')}</p>
      )}

      <div className="voice-controls">
        {!recording ? (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void beginRecording()}
            disabled={starting || analysisBusy}
          >
            <Icon name="mic" />
            {starting ? t('voice.requestingPermission') : t('voice.start')}
          </button>
        ) : (
          <button type="button" className="btn btn-secondary" onClick={stop}>
            <Icon name="stop" />
            {t('voice.stop')}
          </button>
        )}
        {blob && !transcribing && (
          <button type="button" className="btn btn-secondary" onClick={discardRecording}>
            <Icon name="trash" />
            {t('voice.discard')}
          </button>
        )}
        <span className="voice-clock" aria-label={t('voice.elapsed', { time: elapsed(elapsedSeconds) })}>
          {recording && <span className="voice-recording-dot" aria-hidden="true" />}
          {elapsed(elapsedSeconds)} / {elapsed(maxSeconds)}
        </span>
      </div>

      <p className="hint" role="status" aria-live="polite">
        {recording
          ? t('voice.recording')
          : starting
            ? t('voice.requestingPermission')
            : t('voice.recordingStopped')}
      </p>
      {error && <p className="field-error" role="alert">{t(recordingErrorKeys[error])}</p>}

      {blob && audioUrl && (
        <div className="voice-preview">
          <label htmlFor="voice-preview-audio">{t('voice.preview')}</label>
          <audio id="voice-preview-audio" controls src={audioUrl} />
          <p className="hint">{t('voice.audioSize', {
            size: formatMegabytes(blob.size, ui),
            max: formatMegabytes(maxAudioBytes, ui),
          })}</p>
        </div>
      )}

      {blob && !transcription && (
        <div className="voice-controls">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => void requestTranscription()}
            disabled={transcribing || analysisBusy}
          >
            <Icon name={transcribing ? 'hourglass' : 'file'} />
            {transcribing ? t('voice.transcribing') : t('voice.transcribe')}
          </button>
          {transcribing && (
            <button type="button" className="btn btn-quiet" onClick={cancelTranscription}>
              {t('voice.cancel')}
            </button>
          )}
        </div>
      )}

      {transcribeError && (
        <p className="notice danger" role="alert">
          {tc(`errors.${errorKey(transcribeError.code)}`)}
          {transcribeError.retryable && blob && (
            <button
              type="button"
              className="btn btn-quiet btn-sm"
              onClick={() => void requestTranscription()}
            >
              {t('voice.retry')}
            </button>
          )}
        </p>
      )}

      {transcription && (
        <div className="voice-transcript">
          <label htmlFor="voice-transcript">{t('voice.transcriptLabel')}</label>
          {transcription.transcription_status === 'empty' ? (
            <p className="notice warn" role="status">{t('voice.noSpeech')}</p>
          ) : (
            <>
              <p className="hint">
                {t('voice.detectedLanguage', {
                  language: transcription.detected_language === 'mixed'
                    ? t('voice.languages.mixed')
                    : transcription.detected_language === 'unknown'
                      ? t('voice.languages.unknown')
                      : nativeLanguageNames[transcription.detected_language],
                })}
              </p>
              <textarea
                id="voice-transcript"
                value={transcript}
                onChange={(event) => setTranscript(event.target.value)}
                lang={transcription.detected_language === 'unknown' ||
                  transcription.detected_language === 'mixed'
                  ? undefined
                  : langTag(transcription.detected_language)}
                rows={6}
              />
              {transcription.transcript_truncated && (
                <p className="notice warn" role="status">{t('voice.truncated')}</p>
              )}
              <ul className="hint">
                {transcription.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}
              </ul>
              <p className="notice">{t('voice.reviewBeforeAnalysis')}</p>
              {analysisDisclosure && (
                <p className="notice voice-disclosure">{analysisDisclosure}</p>
              )}
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void analyzeTranscript()}
                disabled={!transcript.trim() || analysisBusy}
              >
                <Icon name={analysisBusy ? 'hourglass' : 'search'} />
                {analysisBusy ? t('voice.analysing') : t('voice.analyse')}
              </button>
            </>
          )}
        </div>
      )}
    </section>
  );
}
