import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import './read-aloud.css';

type Playback = 'idle' | 'speaking' | 'paused';

function findVoice(voices: SpeechSynthesisVoice[], language: string) {
  const wanted = language.toLowerCase();
  const parts = wanted.split('-');
  const hasScript = parts.some((part) => part.length === 4);
  return voices.find((voice) => {
    const candidate = voice.lang.toLowerCase();
    return candidate === wanted ||
      candidate.startsWith(`${wanted}-`) ||
      (!hasScript && candidate.startsWith(`${parts[0]}-`));
  });
}

export function ReadAloud({
  text,
  language,
  label,
}: {
  text: string;
  language: string;
  label: string;
}) {
  const { t } = useTranslation('report');
  const [supported, setSupported] = useState(false);
  const [voiceAvailable, setVoiceAvailable] = useState(false);
  const [playback, setPlayback] = useState<Playback>('idle');
  const [failed, setFailed] = useState(false);
  const activeUtterance = useRef<SpeechSynthesisUtterance | null>(null);

  useEffect(() => {
    const synthesis = window.speechSynthesis;
    if (!synthesis || typeof SpeechSynthesisUtterance === 'undefined') return;
    setSupported(true);
    const updateVoices = () => setVoiceAvailable(!!findVoice(synthesis.getVoices(), language));
    updateVoices();
    synthesis.addEventListener('voiceschanged', updateVoices);
    return () => {
      synthesis.removeEventListener('voiceschanged', updateVoices);
      activeUtterance.current = null;
      synthesis.cancel();
    };
  }, [language]);

  function speak() {
    const synthesis = window.speechSynthesis;
    if (!synthesis || !voiceAvailable || !text.trim()) return;
    const voice = findVoice(synthesis.getVoices(), language);
    if (!voice) {
      setVoiceAvailable(false);
      return;
    }
    activeUtterance.current = null;
    synthesis.cancel();
    setFailed(false);
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language;
    utterance.voice = voice;
    utterance.onend = () => {
      if (activeUtterance.current === utterance) {
        activeUtterance.current = null;
        setPlayback('idle');
      }
    };
    utterance.onerror = (event) => {
      if (activeUtterance.current !== utterance) return;
      activeUtterance.current = null;
      setPlayback('idle');
      if (event.error !== 'interrupted' && event.error !== 'canceled') setFailed(true);
    };
    activeUtterance.current = utterance;
    synthesis.speak(utterance);
    setPlayback('speaking');
  }

  function togglePause() {
    const synthesis = window.speechSynthesis;
    if (!synthesis) return;
    if (playback === 'paused') {
      synthesis.resume();
      setPlayback('speaking');
    } else {
      synthesis.pause();
      setPlayback('paused');
    }
  }

  function stop() {
    activeUtterance.current = null;
    window.speechSynthesis?.cancel();
    setPlayback('idle');
  }

  const available = supported && voiceAvailable && !!text.trim();
  return (
    <div className="read-aloud">
      <div className="voice-controls">
        <button type="button" className="btn btn-secondary btn-sm" onClick={speak} disabled={!available}>
          {playback === 'speaking' ? t('speech.restart') : label}
        </button>
        {playback !== 'idle' && (
          <>
            <button type="button" className="btn btn-quiet btn-sm" onClick={togglePause}>
              {playback === 'paused' ? t('speech.resume') : t('speech.pause')}
            </button>
            <button type="button" className="btn btn-quiet btn-sm" onClick={stop}>
              {t('speech.stop')}
            </button>
          </>
        )}
      </div>
      {!supported && <p className="hint" role="status">{t('speech.unsupported')}</p>}
      {supported && !voiceAvailable && (
        <p className="hint" role="status">{t('speech.noVoice')}</p>
      )}
      {failed && <p className="hint" role="status">{t('speech.failed')}</p>}
    </div>
  );
}
