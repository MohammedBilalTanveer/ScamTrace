import { useEffect, useState } from 'react';
import { Icon } from '../../components/ui/Icon';
import { useToast } from '../../components/ui/Widgets';
import { api } from '../../lib/api-client';
import { maskSensitive } from '../../lib/privacy';
import { categoryLabels } from '../../lib/labels';
import { languages, type AnalysisResponse, type Language } from '../../types/api';

const languageNames: Record<Language, string> = {
  en: 'English',
  hi: 'हिन्दी (Hindi)',
  te: 'తెలుగు (Telugu)',
  ta: 'தமிழ் (Tamil)',
  bn: 'বাংলা (Bengali)',
  mr: 'मराठी (Marathi)',
};

/** Local, privacy-safe draft used when the backend cannot be reached. Always English. */
export function buildLocalSummary(result: AnalysisResponse): string {
  const kinds = result.secondary_categories.slice(0, 3).map((c) => categoryLabels[c].toLowerCase());
  const lines = [
    'Scam warning: I checked a message that looks suspicious.',
    kinds.length ? `It shows signs of: ${kinds.join(', ')}.` : 'It has some warning signs.',
    'Safest step: do not click links, reply, share codes or send money. Check with the organisation using contact details you already trust.',
    'This is an automatic safety summary, not proof. Personal details were removed.',
  ];
  return maskSensitive(lines.join('\n'));
}

export function FamilyRelay({ result }: { result: AnalysisResponse }) {
  const [language, setLanguage] = useState<Language>('en');
  const [text, setText] = useState(() => buildLocalSummary(result));
  const [note, setNote] = useState<string | null>(null);
  const toast = useToast();
  const [status, setStatus] = useState('');
  const say = (msg: string, warn = false) => {
    setStatus(msg);
    toast(msg, warn ? 'warn' : 'ok');
  };

  useEffect(() => {
    const ctl = new AbortController();
    setNote(null);
    api
      .familySummary(
        {
          summary: buildLocalSummary(result),
          findings_categories: result.secondary_categories,
          language,
          analysis_id: result.analysis_id,
        },
        ctl.signal,
      )
      .then((r) => {
        setText(maskSensitive(r.text));
        setNote(r.translation_note ?? null);
      })
      .catch(() => {
        if (ctl.signal.aborted) return;
        setText(buildLocalSummary(result));
        setNote(
          language === 'en'
            ? null
            : 'Translation is unavailable right now, so this is shown in English.',
        );
      });
    return () => ctl.abort();
  }, [language, result]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      say('Copied to clipboard.');
    } catch {
      say('Could not copy automatically. Select the text and copy it manually.', true);
    }
  }

  async function share() {
    if (!navigator.share) {
      say('Sharing is not supported on this device. Use Copy or Download instead.', true);
      return;
    }
    try {
      await navigator.share({ title: 'Scam warning', text });
      say('Share sheet opened.');
    } catch {
      say('Sharing was cancelled or blocked. Use Copy or Download instead.', true);
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'scam-warning.txt';
    a.click();
    URL.revokeObjectURL(url);
    say('Downloaded.');
  }

  return (
    <section aria-labelledby="relay-h" className="stack">
      <div className="card-head">
        <span className="icon-tile">
          <Icon name="users" />
        </span>
        <h2 id="relay-h">Family Safety Relay</h2>
      </div>
      <p className="muted">
        A short warning you can share. Phone numbers, emails, account IDs, codes and links are
        removed. Nothing is sent automatically.
      </p>
      <div>
        <label htmlFor="relay-lang">Language</label>
        <select
          id="relay-lang"
          value={language}
          onChange={(e) => setLanguage(e.target.value as Language)}
        >
          {languages.map((l) => (
            <option key={l} value={l}>
              {languageNames[l]}
            </option>
          ))}
        </select>
      </div>
      {note && <p className="notice warn">{note}</p>}
      <div>
        <label htmlFor="relay-preview">Preview (you can edit before sharing)</label>
        <textarea
          id="relay-preview"
          value={text}
          onChange={(e) => setText(e.target.value)}
          lang={language}
          style={{ minHeight: 160 }}
        />
      </div>
      <p className="hint">AI-generated safety summary. Check it reads correctly before sharing.</p>
      <div className="btn-row">
        <button type="button" className="btn btn-secondary" onClick={() => void share()}>
          <Icon name="share" />
          Share
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => void copy()}>
          <Icon name="copy" />
          Copy
        </button>
        <button type="button" className="btn btn-secondary" onClick={download}>
          <Icon name="download" />
          Download
        </button>
      </div>
      <p className="sr-only">{status}</p>
    </section>
  );
}
