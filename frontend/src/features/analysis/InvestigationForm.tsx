import { useRef, useState, type DragEvent, type KeyboardEvent } from 'react';
import { PrivacyNotice } from '../../components/ui/Feedback';
import { Icon, type IconName } from '../../components/ui/Icon';
import { Steps } from '../../components/ui/Widgets';
import { useMeta } from '../../hooks/useMeta';
import { validateImage, validateText, validateUrl } from '../../lib/validators';
import { useInvestigation, type Submission } from './InvestigationContext';

type Mode = 'text' | 'url' | 'email' | 'image';

const modes: { id: Mode; label: string; icon: IconName }[] = [
  { id: 'text', label: 'Message', icon: 'message' },
  { id: 'url', label: 'Link', icon: 'link' },
  { id: 'email', label: 'Email', icon: 'mail' },
  { id: 'image', label: 'Screenshot', icon: 'image' },
];

const runSteps: { label: string; icon: IconName }[] = [
  { label: 'Checked your input', icon: 'check' },
  { label: 'Sending securely', icon: 'upload' },
  { label: 'Analysing', icon: 'search' },
  { label: 'Building report', icon: 'file' },
];

export function InvestigationForm({ onDone }: { onDone: () => void }) {
  const { phase, error, submit, cancel, clear } = useInvestigation();
  const { limits, meta, failed } = useMeta();
  const [mode, setMode] = useState<Mode>('text');
  const [text, setText] = useState('');
  const [url, setUrl] = useState('');
  const [raw, setRaw] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [over, setOver] = useState(false);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const tabRefs = useRef<Record<Mode, HTMLButtonElement | null>>({
    text: null,
    url: null,
    email: null,
    image: null,
  });
  const busy = phase === 'submitting' || phase === 'processing';
  const canRetry = phase === 'failed' && !!error?.retryable;

  function onTabKey(e: KeyboardEvent<HTMLButtonElement>) {
    const i = modes.findIndex((m) => m.id === mode);
    let next = i;
    if (e.key === 'ArrowRight') next = (i + 1) % modes.length;
    else if (e.key === 'ArrowLeft') next = (i - 1 + modes.length) % modes.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = modes.length - 1;
    else return;
    e.preventDefault();
    const target = modes[next]!.id;
    setMode(target);
    setFieldError(null);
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
      setFieldError('That file is too large. Please paste the email text instead.');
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

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    void run();
  }

  async function run() {
    let problem: string | null = null;
    let submission: Submission | null = null;
    if (mode === 'text') {
      problem = validateText(text, limits);
      submission = { mode, text };
    } else if (mode === 'url') {
      problem = validateUrl(url, limits);
      submission = { mode, url: url.trim() };
    } else if (mode === 'email') {
      problem = validateText(raw, limits);
      submission = { mode, raw };
    } else {
      problem = validateImage(file, limits);
      if (file) submission = { mode, file };
    }
    setFieldError(problem);
    if (problem || !submission) return;
    if (await submit(submission)) onDone();
  }

  function clearAll() {
    setText('');
    setUrl('');
    setRaw('');
    setFile(null);
    setFieldError(null);
    clear();
  }

  const errId = fieldError ? 'field-error' : undefined;
  const describedBy = ['privacy-note', 'limits-note', errId].filter(Boolean).join(' ');

  return (
    <form onSubmit={onSubmit} noValidate aria-label="Investigate something suspicious">
      {meta?.mode === 'degraded_demo' && (
        <p className="notice warn">
          <strong>Demo mode:</strong> the service is running without live AI. Results use rule
          checks only and the report will say so.
        </p>
      )}
      {failed && (
        <p className="notice warn" role="status">
          We could not reach the analysis service yet. You can still try, or practise in ScamScene,
          which works offline.
        </p>
      )}

      <div role="tablist" aria-label="What would you like to check?" className="tabs">
        {modes.map((m) => (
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
            onClick={() => {
              setMode(m.id);
              setFieldError(null);
            }}
            onKeyDown={onTabKey}
          >
            <Icon name={m.icon} />
            {m.label}
          </button>
        ))}
      </div>

      <div role="tabpanel" id="input-panel" aria-labelledby={`tab-${mode}`}>
        {mode === 'text' && (
          <div>
            <label htmlFor="in-text">Paste the suspicious message</label>
            <textarea
              id="in-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              aria-invalid={!!fieldError}
              aria-describedby={describedBy}
              autoComplete="off"
              spellCheck={false}
            />
            <p className="hint" id="limits-note">
              {Array.from(text).length.toLocaleString()} of {limits.max_text_chars.toLocaleString()}{' '}
              characters
            </p>
          </div>
        )}
        {mode === 'url' && (
          <div>
            <label htmlFor="in-url">Paste the link (we will not open it)</label>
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
              Only http:// and https:// links, up to {limits.max_url_chars.toLocaleString()}{' '}
              characters. We analyse the address itself and never visit it.
            </p>
          </div>
        )}
        {mode === 'email' && (
          <div>
            <label htmlFor="in-email">Paste the email (include headers if you can)</label>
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
              {Array.from(raw).length.toLocaleString()} of {limits.max_text_chars.toLocaleString()}{' '}
              characters. Without headers we cannot check who really sent it.
            </p>
            <label htmlFor="in-eml" className="hint" style={{ marginTop: '0.8rem' }}>
              Or load a .eml or .txt file into the box above (read in your browser only)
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
          <div>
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
                <strong>Drag a screenshot here</strong>, or choose one:
              </p>
              <label
                htmlFor="in-file"
                className="btn btn-secondary"
                style={{ cursor: 'pointer', display: 'inline-flex' }}
              >
                <Icon name="image" />
                Choose image
              </label>
              <input
                id="in-file"
                className="sr-only"
                type="file"
                accept={limits.image_types.join(',')}
                onChange={(e) => chooseFile(e.target.files?.[0])}
                aria-describedby={describedBy}
              />
              <p className="hint" id="limits-note">
                PNG, JPEG or WebP, up to {(limits.max_upload_bytes / 1048576).toFixed(0)} MB. Text
                is read from the picture and may be incomplete.
              </p>
              {file && (
                <p>
                  <span className="file-chip">
                    <Icon name="check-circle" />
                    Selected: <strong>{file.name}</strong> ({(file.size / 1024).toFixed(0)} KB)
                  </span>
                </p>
              )}
            </div>
          </div>
        )}
        {fieldError && (
          <p className="field-error" id="field-error" role="alert">
            {fieldError}
          </p>
        )}
      </div>

      <PrivacyNotice lookup={mode === 'url' || mode === 'text' || mode === 'email'} />

      <div role="status" aria-live="polite" className="hint">
        {busy && 'Analysing. This can take a few seconds.'}
        {phase === 'cancelled' && 'Analysis cancelled.'}
        {canRetry && 'Analysis failed. You can use the Try again button.'}
      </div>
      {busy && (
        <Steps
          label="Analysis progress"
          steps={runSteps}
          current={phase === 'submitting' ? 1 : 2}
        />
      )}
      {phase === 'failed' && error && (
        <p className="notice danger" role="alert">
          {error.message}
          {error.requestId && <span className="hint"> Reference: {error.requestId}</span>}
        </p>
      )}

      <div className="btn-row">
        <button type="submit" className="btn btn-primary" disabled={busy} aria-busy={busy}>
          <Icon name={busy ? 'hourglass' : 'search'} />
          {busy ? 'Analysing…' : 'Analyse'}
        </button>
        {canRetry && (
          <button type="button" className="btn btn-secondary" onClick={() => void run()}>
            <Icon name="refresh" />
            Try again
          </button>
        )}
        {busy && (
          <button type="button" className="btn btn-secondary" onClick={cancel}>
            <Icon name="x" />
            Cancel
          </button>
        )}
        <button type="button" className="btn btn-quiet" onClick={clearAll}>
          <Icon name="trash" />
          Clear
        </button>
      </div>
    </form>
  );
}
