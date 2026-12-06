import {
  useEffect,
  useRef,
  useState,
  type DragEvent,
  type FormEvent,
  type KeyboardEvent,
} from 'react';
import { useTranslation } from 'react-i18next';
import { PrivacyNotice } from '../../components/ui/Feedback';
import { Icon, type IconName } from '../../components/ui/Icon';
import { Steps } from '../../components/ui/Widgets';
import { getSample } from '../../data/samples';
import { useMeta } from '../../hooks/useMeta';
import { langTag, nativeLanguageNames } from '../../i18n/config';
import { formatMegabytes, formatNumber } from '../../i18n/format';
import { useUiLanguage } from '../../i18n/useLocale';
import {
  defaultReportLanguage,
  inputLanguageOptions,
  reportLanguageOptions,
} from '../../lib/languages';
import {
  validateImage,
  validateText,
  validateUrl,
  type ValidationIssue,
} from '../../lib/validators';
import { errorKey } from '../../lib/errors';
import type { InputLanguage, Language } from '../../types/api';
import { VoiceInput } from '../voice/VoiceInput';
import { useInvestigation, type Submission } from './InvestigationContext';

export type Mode = 'text' | 'url' | 'email' | 'image' | 'voice';

const modes: { id: Mode; icon: IconName }[] = [
  { id: 'text', icon: 'message' },
  { id: 'url', icon: 'link' },
  { id: 'email', icon: 'mail' },
  { id: 'image', icon: 'image' },
  { id: 'voice', icon: 'mic' },
];

export function InvestigationForm({
  onDone,
  initialSampleId,
  onModeChange,
}: {
  onDone: () => void;
  /** Fictional sample to prefill (from the home page); never user content. */
  initialSampleId?: string;
  onModeChange?: (mode: Mode) => void;
}) {
  const { t } = useTranslation('investigate');
  const { t: tc } = useTranslation();
  const ui = useUiLanguage();
  const { phase, error, submit, cancel, clear } = useInvestigation();
  const { limits, meta, failed } = useMeta();
  const voiceConfig =
    meta &&
    meta.input_modes.includes('voice') &&
    meta.features.voice_transcription === true &&
    meta.limits.max_audio_bytes !== undefined &&
    meta.limits.max_audio_seconds !== undefined
      ? {
          maxAudioBytes: meta.limits.max_audio_bytes,
          maxSeconds: meta.limits.max_audio_seconds,
          transcriptionDisclosure: meta.privacy.transcription_disclosure ?? null,
          analysisDisclosure: meta.privacy.provider_disclosure ?? null,
        }
      : null;
  const voiceEnabled = voiceConfig !== null;
  const availableModes = modes.filter((item) => item.id !== 'voice' || voiceEnabled);
  const [mode, setModeState] = useState<Mode>('text');
  const [text, setText] = useState(() => getSample(initialSampleId)?.text ?? '');
  const [url, setUrl] = useState('');
  const [raw, setRaw] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [over, setOver] = useState(false);
  const [fieldError, setFieldError] = useState<ValidationIssue | null>(null);
  const [inputLanguage, setInputLanguage] = useState<InputLanguage>('auto');
  const reportOptions = reportLanguageOptions(meta);
  // `null` = follow the UI language until the user picks a report language explicitly.
  const [reportChoice, setReportChoice] = useState<Language | null>(null);
  const reportLanguage =
    reportChoice && reportOptions.includes(reportChoice)
      ? reportChoice
      : defaultReportLanguage(ui, reportOptions);
  const [elapsed, setElapsed] = useState(0);
  const tabRefs = useRef<Record<Mode, HTMLButtonElement | null>>({
    text: null,
    url: null,
    email: null,
    image: null,
    voice: null,
  });
  const busy = phase === 'submitting' || phase === 'processing';
  const canRetry = phase === 'failed' && !!error?.retryable;

  useEffect(() => {
    if (mode === 'voice' && !voiceEnabled) {
      setModeState('text');
      setFieldError(null);
      onModeChange?.('text');
    }
  }, [mode, onModeChange, voiceEnabled]);

  // Elapsed-time readout while waiting (visual only; the live region announces the stage).
  useEffect(() => {
    if (!busy) return;
    setElapsed(0);
    const started = Date.now();
    const id = window.setInterval(
      () => setElapsed(Math.floor((Date.now() - started) / 1000)),
      1000,
    );
    return () => window.clearInterval(id);
  }, [busy]);

  function setMode(next: Mode) {
    setModeState(next);
    setFieldError(null);
    onModeChange?.(next);
  }

  function onTabKey(e: KeyboardEvent<HTMLButtonElement>) {
    const i = availableModes.findIndex((m) => m.id === mode);
    let next = i;
    if (e.key === 'ArrowRight') next = (i + 1) % availableModes.length;
    else if (e.key === 'ArrowLeft') next = (i - 1 + availableModes.length) % availableModes.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = availableModes.length - 1;
    else return;
    e.preventDefault();
    const target = availableModes[next]!.id;
    setMode(target);
    tabRefs.current[target]?.focus();
  }

  function chooseFile(f: File | undefined) {
    if (!f) return;
    setFieldError(null);
    setFile(f);
  }

  async function readEmailFile(f: File | undefined) {
    if (!f) return;
    if (f.size > limits.max_text_chars * 4) {
      setFieldError({ key: 'emailFileTooLarge' });
      return;
    }
    setRaw(await f.text());
    setFieldError(null);
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setOver(false);
    chooseFile(e.dataTransfer.files[0]);
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void run();
  }

  async function run() {
    if (mode === 'voice') return;
    let problem: ValidationIssue | null = null;
    let submission: Submission | null = null;
    const langs = { input_language: inputLanguage, response_language: reportLanguage };
    if (mode === 'text') {
      problem = validateText(text, limits);
      submission = { mode, text, langs };
    } else if (mode === 'url') {
      problem = validateUrl(url, limits);
      submission = { mode, url: url.trim(), langs };
    } else if (mode === 'email') {
      problem = validateText(raw, limits);
      submission = { mode, raw, langs };
    } else {
      problem = validateImage(file, limits);
      if (file) submission = { mode, file, langs };
    }
    setFieldError(problem);
    if (problem || !submission) return;
    if (await submit(submission)) onDone();
  }

  async function analyzeVoiceTranscript(
    transcript: string,
    transcriptLanguage: InputLanguage,
  ): Promise<boolean> {
    const problem = validateText(transcript, limits);
    setFieldError(problem);
    if (problem) return false;
    const submission: Submission = {
      mode: 'text',
      text: transcript,
      langs: {
        input_language: transcriptLanguage,
        response_language: reportLanguage,
        input_source: 'voice_transcript',
      },
    };
    const completed = await submit(submission);
    if (completed) onDone();
    return completed;
  }

  function clearAll() {
    if (mode === 'voice') setMode('text');
    setText('');
    setUrl('');
    setRaw('');
    setFile(null);
    setFieldError(null);
    clear();
  }

  const errId = fieldError ? 'field-error' : undefined;
  const describedBy = ['limits-note', errId].filter(Boolean).join(' ');
  const maxChars = formatNumber(limits.max_text_chars, ui);
  const runSteps: { label: string; icon: IconName }[] = [
    { label: t('progress.checked'), icon: 'check' },
    { label: t('progress.sending'), icon: 'upload' },
    { label: t('progress.analysing'), icon: 'search' },
    { label: t('progress.building'), icon: 'file' },
  ];
  const fieldErrorText = fieldError
    ? t(`validation.${fieldError.key}`, {
        ...fieldError.values,
        max: fieldError.values?.max !== undefined ? formatNumber(fieldError.values.max, ui) : '',
      })
    : null;

  return (
    <form onSubmit={onSubmit} noValidate aria-label={t('formLabel')} className="invest-form">
      {meta?.mode === 'degraded_demo' && (
        <p className="notice warn">
          <strong>{t('demoMode.title')}</strong> {t('demoMode.body')}
        </p>
      )}
      {failed && (
        <p className="notice warn" role="status">
          {t('offline')}
        </p>
      )}

      <div role="tablist" aria-label={t('modesLabel')} className="tabs segmented">
        {availableModes.map((m) => (
          <button
            key={m.id}
            ref={(el) => {
              tabRefs.current[m.id] = el;
            }}
            type="button"
            role="tab"
            id={`tab-${m.id}`}
            aria-selected={mode === m.id}
            aria-controls="input-panel"
            tabIndex={mode === m.id ? 0 : -1}
            className="tab"
            onClick={() => setMode(m.id)}
            onKeyDown={onTabKey}
          >
            <Icon name={m.icon} />
            {t(`modes.${m.id}`)}
          </button>
        ))}
      </div>

      <div role="tabpanel" id="input-panel" aria-labelledby={`tab-${mode}`} className="input-panel">
        {mode === 'text' && (
          <div>
            <label htmlFor="in-text">{t('text.label')}</label>
            <textarea
              id="in-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              aria-invalid={!!fieldError}
              aria-describedby={describedBy}
              autoComplete="off"
              spellCheck={false}
              placeholder={t('text.placeholder')}
              lang={inputLanguage === 'auto' ? undefined : langTag(inputLanguage)}
            />
            <p className="hint" id="limits-note">
              {t('text.count', { count: Array.from(text).length, max: maxChars })}
            </p>
          </div>
        )}
        {mode === 'url' && (
          <div>
            <label htmlFor="in-url">{t('url.label')}</label>
            <input
              id="in-url"
              type="text"
              inputMode="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              aria-invalid={!!fieldError}
              aria-describedby={describedBy}
              autoComplete="off"
              spellCheck={false}
              placeholder="https://"
            />
            <p className="hint" id="limits-note">
              {t('url.hint', { max: formatNumber(limits.max_url_chars, ui) })}
            </p>
          </div>
        )}
        {mode === 'email' && (
          <div>
            <label htmlFor="in-email">{t('email.label')}</label>
            <textarea
              id="in-email"
              value={raw}
              onChange={(e) => setRaw(e.target.value)}
              aria-invalid={!!fieldError}
              aria-describedby={describedBy}
              autoComplete="off"
              spellCheck={false}
            />
            <p className="hint" id="limits-note">
              {t('email.hint', { count: Array.from(raw).length, max: maxChars })}
            </p>
            <label htmlFor="in-eml" className="hint" style={{ marginTop: '0.8rem' }}>
              {t('email.fileLabel')}
            </label>
            <input
              id="in-eml"
              type="file"
              accept=".eml,.txt,message/rfc822,text/plain"
              onChange={(e) => void readEmailFile(e.target.files?.[0])}
            />
          </div>
        )}
        {mode === 'image' && (
          <div
            className="dropzone"
            data-over={over}
            onDragOver={(e) => {
              e.preventDefault();
              setOver(true);
            }}
            onDragLeave={() => setOver(false)}
            onDrop={onDrop}
          >
            <span className="icon-tile">
              <Icon name="upload" />
            </span>
            <p>
              <strong>{t('image.drag')}</strong> {t('image.or')}
            </p>
            {/* Keyboard alternative to drag and drop: the real file input, styled via its label. */}
            <input
              id="in-file"
              className="sr-only file-input"
              type="file"
              accept={limits.image_types.join(',')}
              onChange={(e) => chooseFile(e.target.files?.[0])}
              aria-describedby={describedBy}
            />
            <label htmlFor="in-file" className="btn btn-secondary file-label">
              <Icon name="image" />
              {t('image.choose')}
            </label>
            <p className="hint" id="limits-note">
              {t('image.hint', { mb: formatMegabytes(limits.max_upload_bytes, ui) })}
            </p>
            {file && (
              <p>
                <span className="file-chip">
                  <Icon name="check-circle" />
                  {t('image.selected')} <strong>{file.name}</strong> (
                  {formatNumber(Math.round(file.size / 1024), ui)} KB)
                </span>
              </p>
            )}
          </div>
        )}
        {mode === 'voice' && voiceConfig && (
          <VoiceInput
            inputLanguage={inputLanguage}
            maxAudioBytes={voiceConfig.maxAudioBytes}
            maxSeconds={voiceConfig.maxSeconds}
            transcriptionDisclosure={voiceConfig.transcriptionDisclosure}
            analysisDisclosure={voiceConfig.analysisDisclosure}
            analysisBusy={busy}
            onAnalyze={analyzeVoiceTranscript}
          />
        )}
        {fieldErrorText && (
          <p className="field-error" id="field-error" role="alert">
            {fieldErrorText}
          </p>
        )}
      </div>

      <fieldset className="lang-row" disabled={busy}>
        <legend className="sr-only">{t('languages.legend')}</legend>
        <div>
          <label htmlFor="in-lang">{t('languages.input')}</label>
          <select
            id="in-lang"
            value={inputLanguage}
            onChange={(e) => setInputLanguage(e.target.value as InputLanguage)}
            aria-describedby="in-lang-hint"
          >
            {inputLanguageOptions.map((code) => (
              <option key={code} value={code} lang={code === 'auto' ? undefined : langTag(code)}>
                {code === 'auto' ? tc('language.names.auto') : nativeLanguageNames[code]}
              </option>
            ))}
          </select>
          <p className="hint" id="in-lang-hint">
            {t('languages.inputHint')}
          </p>
        </div>
        <div>
          <label htmlFor="out-lang">{t('languages.report')}</label>
          <select
            id="out-lang"
            value={reportLanguage}
            onChange={(e) => setReportChoice(e.target.value as Language)}
            aria-describedby="out-lang-hint"
          >
            {reportOptions.map((code) => (
              <option key={code} value={code} lang={langTag(code)}>
                {nativeLanguageNames[code]}
              </option>
            ))}
          </select>
          <p className="hint" id="out-lang-hint">
            {t('languages.reportHint')}
          </p>
        </div>
      </fieldset>

      <PrivacyNotice
        lookup={mode !== 'image'}
        providerDisclosure={meta?.privacy.provider_disclosure}
      />

      <div role="status" aria-live="polite" className="hint">
        {busy && t('status.busy')}
        {phase === 'cancelled' && t('status.cancelled')}
        {canRetry && t('status.retry')}
      </div>
      {busy && (
        <div className="run-progress">
          <Steps
            label={t('progress.label')}
            steps={runSteps}
            current={phase === 'submitting' ? 1 : 2}
            doneText={tc('done')}
          />
          <span className="hint" aria-hidden="true">
            {t('progress.elapsed', { seconds: formatNumber(elapsed, ui) })}
          </span>
        </div>
      )}
      {phase === 'failed' && error && (
        <p className="notice danger" role="alert">
          {tc(`errors.${errorKey(error.code)}`)}
          {error.requestId && (
            <span className="hint"> {tc('errors.reference', { id: error.requestId })}</span>
          )}
        </p>
      )}

      {mode !== 'voice' && (
        <div className="btn-row form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy} aria-busy={busy}>
            <Icon name={busy ? 'hourglass' : 'search'} />
            {busy ? t('actions.analysing') : t('actions.analyse')}
          </button>
          {canRetry && (
            <button type="button" className="btn btn-secondary" onClick={() => void run()}>
              <Icon name="refresh" />
              {tc('actions.tryAgain')}
            </button>
          )}
          {busy && (
            <button type="button" className="btn btn-secondary" onClick={cancel}>
              <Icon name="x" />
              {t('actions.cancel')}
            </button>
          )}
        </div>
      )}
      <div className="btn-row form-actions">
        <button type="button" className="btn btn-quiet" onClick={clearAll}>
          <Icon name="trash" />
          {t('actions.clear')}
        </button>
      </div>
    </form>
  );
}
