/**
 * Typed mock fixtures used only when VITE_USE_MOCKS=true. They are clearly labelled as demo
 * output (engine.mode = "degraded_demo", llm_used = false) and never pretend to be live AI.
 */
import { offlinePlan } from '../data/coach';
import { maskSensitive } from './privacy';
import { toCodePoints } from './text';
import { defaultLimits } from './config';
import type {
  InputLanguage,
  Transcription,
  AnalysisLanguage,
  AnalysisResponse,
  Category,
  DetectedLanguage,
  FamilySummary,
  Finding,
  Language,
  LanguageDetail,
  Meta,
  SafetyPlan,
} from '../types/api';
import type { AnalyzeLanguages, CoachRequest, FamilySummaryRequest } from './api-client';

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export async function meta(): Promise<Meta> {
  await delay(50);
  return {
    version: 'mock',
    mode: 'degraded_demo',
    input_modes: ['text', 'url', 'image', 'email'],
    limits: defaultLimits,
    features: { llm: false, llm_provider: 'none', url_intel: false, ocr: false, email_file: false },
    languages: ['en', 'hi', 'kn'],
    rules_version: 'mock-0',
    privacy: {
      stores_content: false,
      notice: 'Mock mode: nothing is sent anywhere.',
      provider_disclosure: null,
      transcription_disclosure: null,
    },
    language_details: mockLanguageDetails,
    input_language_detection: true,
    report_language_mode: 'catalog',
    provider_status: 'unconfigured',
  };
}

/** Mirrors the backend registry shape (contract §8.5). hi/kn catalogs are unreviewed drafts. */
const detail = (
  code: Language,
  native_label: string,
  english_label: string,
  script: string,
  status: LanguageDetail['report'],
  detection: LanguageDetail['detection'],
): LanguageDetail => ({
  code,
  native_label,
  english_label,
  script,
  report: status,
  coach: status,
  relay: status,
  detection,
  beta: status !== 'reviewed',
});

export const mockLanguageDetails: LanguageDetail[] = [
  detail('en', 'English', 'English', 'Latn', 'reviewed', 'strong'),
  detail('hi', 'हिन्दी', 'Hindi', 'Deva', 'unreviewed', 'basic'),
  detail('kn', 'ಕನ್ನಡ', 'Kannada', 'Knda', 'unreviewed', 'basic'),
  detail('ta', 'தமிழ்', 'Tamil', 'Taml', 'fallback', 'basic'),
  detail('te', 'తెలుగు', 'Telugu', 'Telu', 'fallback', 'basic'),
  detail('bn', 'বাংলা', 'Bengali', 'Beng', 'fallback', 'none'),
  detail('mr', 'मराठी', 'Marathi', 'Deva', 'fallback', 'none'),
  detail('hi-Latn', 'Hinglish', 'Hinglish', 'Latn', 'fallback', 'basic'),
];

/** Script-only detection for the mock (the real backend also uses lexicons). */
function detectScript(text: string): DetectedLanguage {
  const scripts = new Set<DetectedLanguage>();
  if (/[\u0900-\u097F]/.test(text)) scripts.add('hi');
  if (/[\u0C80-\u0CFF]/.test(text)) scripts.add('kn');
  if (/[\u0B80-\u0BFF]/.test(text)) scripts.add('ta');
  if (/[\u0C00-\u0C7F]/.test(text)) scripts.add('te');
  if (/[\u0980-\u09FF]/.test(text)) scripts.add('bn');
  if (/[A-Za-z]{3,}/.test(text)) scripts.add('en');
  if (scripts.size === 0) return 'unknown';
  if (scripts.size > 1) return 'mixed';
  return [...scripts][0]!;
}

/**
 * The mock has no translated catalogs, so it renders English and says so honestly
 * (`fallback`) whenever another response language is requested.
 */
function mockLanguage(text: string, langs: AnalyzeLanguages): AnalysisLanguage {
  const detected = detectScript(text);
  const requested = langs.response_language ?? 'en';
  return {
    detected,
    detection_confidence: detected === 'unknown' || detected === 'mixed' ? 'low' : 'medium',
    input_language: langs.input_language ?? 'auto',
    effective_input_language:
      langs.input_language && langs.input_language !== 'auto' ? langs.input_language : detected,
    response_language: requested,
    rendered_language: 'en',
    translation_status: requested === 'en' ? 'reviewed' : 'fallback',
    notes:
      requested === 'en'
        ? []
        : ['Mock mode has no translated report text, so this report is shown in English.'],
  };
}

interface Rule {
  re: RegExp;
  category: Category;
  severity: Finding['severity'];
  title: string;
  explanation: string;
  action: string;
}

const rules: Rule[] = [
  {
    re: /(?:registration|processing|refundable|security)\s+(?:fee|deposit)[^.\n]*/i,
    category: 'upfront_payment',
    severity: 'high',
    title: 'Upfront payment requested',
    explanation: 'Legitimate employers and services do not ask you to pay before you start.',
    action: 'Do not pay. Verify through contact details you find independently.',
  },
  {
    re: /\b(?:otp|one[- ]time (?:password|code)|verification code)\b[^.\n]*/i,
    category: 'otp_harvesting',
    severity: 'critical',
    title: 'Asks for a code',
    explanation: 'Real organisations never ask you to share OTPs.',
    action: 'Never share the code.',
  },
  {
    re: /\b(?:immediately|within \d+ ?(?:hours?|minutes?)|urgent(?:ly)?|last chance|today only)\b[^.\n]*/i,
    category: 'urgency_pressure',
    severity: 'medium',
    title: 'Pressure to act quickly',
    explanation: 'Urgency is used to stop you from checking.',
    action: 'Pause and verify first.',
  },
  {
    re: /\b(?:account|card)[^.\n]*(?:blocked|suspended|restricted|closed)[^.\n]*/i,
    category: 'fear_or_threat',
    severity: 'high',
    title: 'Threat of account restriction',
    explanation: 'Threats of losing access are a common pressure tactic.',
    action: 'Open your bank’s official app instead.',
  },
  {
    re: /\b(?:earn|guaranteed)[^.\n]*(?:per (?:day|week|month)|returns?)[^.\n]*/i,
    category: 'unrealistic_reward',
    severity: 'medium',
    title: 'Unrealistic earnings or returns',
    explanation: 'Guaranteed high returns for little effort are a warning sign.',
    action: 'Treat as unverified.',
  },
];

export async function analyze(
  mode: 'text' | 'url' | 'image' | 'email',
  input: string,
  langs: AnalyzeLanguages = {},
): Promise<AnalysisResponse> {
  await delay(400);
  const text = input.slice(0, defaultLimits.max_text_chars);
  const cps = toCodePoints(text);
  const findings: Finding[] = [];
  for (const rule of rules) {
    const m = rule.re.exec(text);
    if (!m) continue;
    const start = toCodePoints(text.slice(0, m.index)).length;
    const quote = m[0].trim();
    findings.push({
      id: `finding_${String(findings.length + 1).padStart(3, '0')}`,
      category: rule.category,
      severity: rule.severity,
      confidence: 'medium',
      title: rule.title,
      explanation: rule.explanation,
      evidence: {
        quote,
        start,
        end: start + toCodePoints(quote).length,
        source: mode === 'image' ? 'ocr' : 'user_text',
        component: null,
      },
      recommended_action: rule.action,
      source: 'rule_engine',
    });
  }
  const score = Math.min(
    100,
    findings.reduce((n, f) => n + { low: 5, medium: 15, high: 25, critical: 35 }[f.severity], 0),
  );
  const verdict: AnalysisResponse['verdict'] =
    score >= 70
      ? 'high_risk'
      : score >= 40
        ? 'suspicious'
        : score >= 20
          ? 'some_concerns'
          : 'no_strong_indicators';
  const label = {
    high_risk: 'High risk',
    suspicious: 'Suspicious',
    some_concerns: 'Some concerns',
    no_strong_indicators: 'No strong indicators detected',
    inconclusive: 'Inconclusive',
  }[verdict];
  return {
    analysis_id: `an_mock_${Date.now().toString(36)}`,
    status: 'completed',
    verdict,
    risk_score: score,
    risk_label: label,
    confidence: findings.length > 1 ? 'medium' : 'low',
    primary_category: findings.some((f) => f.category === 'upfront_payment')
      ? 'fake_job_offer'
      : findings.length
        ? 'phishing_credentials'
        : 'none_detected',
    secondary_categories: [...new Set(findings.map((f) => f.category))],
    summary: findings.length
      ? 'Demo fixture: simple pattern matching found the signals listed below. This is not a live analysis.'
      : 'Demo fixture: no strong indicators matched. This does not prove the message is legitimate.',
    findings,
    scam_dna: findings.length
      ? [
          {
            stage: 'requested_action',
            title: 'Requested action',
            description: 'The message asks you to act.',
            finding_ids: findings.map((f) => f.id),
            certainty: 'inferred',
          },
        ]
      : [],
    url_assessment: null,
    extraction: {
      method: mode === 'url' ? 'url_only' : 'direct_text',
      complete: true,
      text: cps.join(''),
      truncated: text.length < input.length,
      notes: ['Mock fixture'],
    },
    intelligence: { provider: 'none', status: 'not_requested', checked_at: null, disclosure: null },
    recommended_actions: [
      {
        priority: 'now',
        title: 'Verify independently',
        description:
          'Contact the sender using details you already trust, not those in the message.',
      },
    ],
    limitations: ['Mock mode: no real analysis was performed.'],
    engine: {
      mode: 'degraded_demo',
      llm_used: false,
      rules_version: 'mock-0',
      notes: ['Frontend mock fixture'],
    },
    score_disclaimer: 'The score is an indicator score, not a probability that this is a scam.',
    created_at: new Date().toISOString(),
    language: mockLanguage(text, langs),
  };
}

export async function coachPlan(req: CoachRequest): Promise<SafetyPlan> {
  await delay(100);
  const plan = offlinePlan(req.situation);
  const requested = req.response_language ?? 'en';
  return { ...plan, translation_status: requested === 'en' ? 'reviewed' : 'fallback' };
}

export async function familySummary(req: FamilySummaryRequest): Promise<FamilySummary> {
  await delay(100);
  return {
    text: maskSensitive(req.summary),
    masked: true,
    language: 'en',
    translation_note: req.language === 'en' ? null : 'Translation is not available in mock mode.',
    translation_status: req.language === 'en' ? 'reviewed' : 'fallback',
  };
}

/** Mock transcription (VITE_USE_MOCKS / tests only): a fixed, fictional transcript. */
export async function transcribe(inputLanguage: InputLanguage = 'auto'): Promise<Transcription> {
  await delay(400);
  return {
    request_id: 'req_mock_transcribe',
    transcription_status: 'completed',
    transcript:
      'This is Northfield Bank. Your account will be blocked today. Please tell me the OTP we just sent to confirm your identity.',
    transcript_truncated: false,
    requested_language: inputLanguage,
    detected_language: 'en',
    language_source: 'detected_from_transcript',
    provider: 'openai',
    model: 'mock-transcriber',
    audio_format: 'webm',
    duration_seconds: null,
    limitations: [
      'Names, numbers and amounts can be misheard. Check the transcript before analysing.',
    ],
  };
}
