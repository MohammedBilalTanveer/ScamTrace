/**
 * Contract-conformant mock responses (docs/API_CONTRACT.md) + route interception.
 * Offsets are Unicode code points; computed here so fixtures can never drift from the text.
 */
import type { Page, Route } from '@playwright/test';

export const MODE = process.env.E2E_MODE ?? 'mock';

export const SCAM_TEXT =
  'Congratulations! Pay a refundable registration fee of Rs 499 to start your work from home job today. Offer valid only today.';

type Span = { quote: string; start: number; end: number };

export function span(text: string, quote: string): Span {
  const chars = Array.from(text);
  const q = Array.from(quote);
  for (let i = 0; i + q.length <= chars.length; i++) {
    if (q.every((c, j) => chars[i + j] === c)) return { quote, start: i, end: i + q.length };
  }
  throw new Error(`quote not in text: ${quote}`);
}

// ---- v1.1 multilingual contract (docs/API_CONTRACT.md section 8) -------------------------------
export type Lang = 'en' | 'hi' | 'kn' | 'ta' | 'te' | 'bn' | 'mr' | 'hi-Latn';
export type TranslationStatus = 'reviewed' | 'unreviewed' | 'ai_assisted' | 'partial' | 'fallback';
export const SUPPORTED_LANGS: Lang[] = ['en', 'hi', 'kn', 'ta', 'te', 'bn', 'mr', 'hi-Latn'];

/** The additive `language` block on every AnalysisResponse. Defaults describe an English->English run. */
export function languageBlock(o: Partial<{
  detected: string; detection_confidence: 'low' | 'medium' | 'high'; input_language: string;
  effective_input_language: string; response_language: Lang; rendered_language: Lang;
  translation_status: TranslationStatus; notes: string[];
}> = {}) {
  const response_language = o.response_language ?? 'en';
  const detected = o.detected ?? 'en';
  return {
    detected, detection_confidence: 'high', input_language: 'auto', effective_input_language: o.detected ?? detected,
    response_language, rendered_language: o.rendered_language ?? response_language,
    translation_status: o.translation_status ?? (response_language === 'en' ? 'reviewed' : 'unreviewed'),
    notes: [] as string[], ...o,
  };
}

export function analysisFor(text: string, overrides: Record<string, unknown> = {}) {
  const fee = span(text, 'Pay a refundable registration fee of Rs 499');
  const urgency = span(text, 'Offer valid only today');
  return {
    analysis_id: 'an_mock_001',
    status: 'completed',
    verdict: 'high_risk',
    risk_score: 78,
    risk_label: 'High risk',
    confidence: 'medium',
    primary_category: 'fake_job_offer',
    secondary_categories: ['upfront_payment', 'urgency_pressure'],
    summary: 'The message asks for an upfront fee and uses urgency without verifiable recruitment details.',
    findings: [
      {
        id: 'finding_001', category: 'upfront_payment', severity: 'high', confidence: 'high',
        title: 'Upfront payment requested',
        explanation: 'The message asks you to pay before the job is independently verified.',
        evidence: { ...fee, source: 'user_text' },
        recommended_action: 'Do not pay. Verify the employer through official channels.',
        source: 'rule_engine',
      },
      {
        id: 'finding_002', category: 'urgency_pressure', severity: 'medium', confidence: 'medium',
        title: 'Time pressure',
        explanation: 'Short deadlines reduce your time to verify.',
        evidence: { ...urgency, source: 'user_text' },
        recommended_action: 'Take time to verify; genuine offers do not vanish in hours.',
        source: 'rule_engine',
      },
    ],
    scam_dna: [
      { stage: 'lure', title: 'Attractive offer', description: 'Opens with a congratulation and a job.', finding_ids: ['finding_002'], certainty: 'inferred' },
      { stage: 'requested_action', title: 'Payment requested', description: 'Asks for a registration fee.', finding_ids: ['finding_001'], certainty: 'supported' },
    ],
    url_assessment: null,
    extraction: { method: 'direct_text', complete: true, text, truncated: false, notes: [] },
    intelligence: { provider: 'none', status: 'not_requested', checked_at: null, disclosure: null },
    recommended_actions: [{ priority: 'now', title: 'Do not pay the fee', description: 'Do not transfer money or share banking details.' }],
    limitations: ['This analysis cannot prove the sender’s identity.'],
    engine: { mode: 'degraded_demo', llm_used: false, rules_version: 'mock', notes: [] },
    score_disclaimer: 'Indicator score, not a probability that a scam has occurred.',
    created_at: new Date().toISOString(),
    language: languageBlock(), // v1.1 additive block; v1 consumers ignore it
    ...overrides,
  };
}

export function errorEnvelope(code: string, message: string, retryable = false) {
  return { error: { code, message, request_id: 'req_mock_001', retryable } };
}

export const META = {
  version: '0.1.0-mock', mode: 'degraded_demo',
  input_modes: ['text', 'url', 'image', 'email'],
  limits: { max_text_chars: 20000, max_upload_bytes: 8388608, max_url_chars: 2048, image_types: ['image/png', 'image/jpeg', 'image/webp'] },
  features: { llm: false, llm_provider: 'none', url_intel: false, ocr: false, email_file: true },
  languages: ['en', 'hi', 'te', 'ta', 'bn', 'mr'], rules_version: 'mock',
  privacy: { stores_content: false, notice: 'Content is not stored.' },
};

/** v1.1 /meta: v1 keys unchanged, plus language_details, provider_status, privacy.provider_disclosure (contract 8.5). */
export const META_V11 = {
  ...META,
  languages: ['en', 'hi', 'kn'],
  language_details: [
    { code: 'en', native_label: 'English', english_label: 'English', script: 'Latin', report: 'reviewed', coach: 'reviewed', relay: 'reviewed', detection: 'strong', beta: false },
    { code: 'hi', native_label: 'हिन्दी', english_label: 'Hindi', script: 'Devanagari', report: 'unreviewed', coach: 'unreviewed', relay: 'unreviewed', detection: 'strong', beta: true },
    { code: 'kn', native_label: 'ಕನ್ನಡ', english_label: 'Kannada', script: 'Kannada', report: 'unreviewed', coach: 'unreviewed', relay: 'unreviewed', detection: 'strong', beta: true },
    { code: 'ta', native_label: 'தமிழ்', english_label: 'Tamil', script: 'Tamil', report: 'fallback', coach: 'fallback', relay: 'fallback', detection: 'basic', beta: true },
  ],
  input_language_detection: true,
  report_language_mode: 'catalog',
  provider_status: 'unconfigured',
  privacy: { stores_content: false, notice: 'Content is not stored.', provider_disclosure: null },
};

const SITUATION_URGENT: Record<string, string> = {
  shared_otp: 'Contact your bank or payment provider right now using the number on your card or in the official app, and ask them to block the transaction.',
  received_only: 'Do not click the link or reply.',
};

export const apiCalls: { url: string; method: string; body: string }[] = [];

/** Intercept every /api/v1 call in mock mode. Pass overrides to simulate failures. */
export async function mockApi(
  page: Page,
  opts: {
    analyze?: (route: Route, text: string) => Promise<void> | void;
    delayMs?: number;
    /** 'v1' serves the original /meta; default serves the v1.1 /meta. */
    meta?: 'v1' | 'v1.1';
    /** Force the translation status on every analyze response (v1.1). Default: derived from the requested language. */
    translationStatus?: TranslationStatus;
    /** Language the mock actually renders in when it is not the requested one (simulates catalog fallback). */
    renderedLanguage?: Lang;
  } = {},
): Promise<void> {
  if (MODE !== 'mock') return;
  // Liveness check used by the wake-up card: the mocked backend is always awake. Tests that
  // simulate a sleeping backend register their own /health/live route afterwards (it wins).
  await page.route('**/health/live', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: '{"status":"ok"}' }),
  );
  await page.route('**/api/v1/**', async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    apiCalls.push({ url: url.pathname, method: req.method(), body: req.postData() ?? '' });
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: 'application/json', headers: { 'x-request-id': 'req_mock_001' }, body: JSON.stringify(body) });
    if (opts.delayMs) await new Promise((r) => setTimeout(r, opts.delayMs));
    const path = url.pathname;
    if (path.endsWith('/meta')) return json(200, opts.meta === 'v1' ? META : META_V11);
    if (path.endsWith('/analyze/text')) {
      const reqBody = JSON.parse(req.postData() ?? '{}') as { text?: string; response_language?: string; input_language?: string; language?: string };
      const text = reqBody.text ?? '';
      const requested = reqBody.response_language ?? reqBody.language; // legacy `language` is an alias
      for (const [field, value] of [['response_language', requested], ['input_language', reqBody.input_language]] as const) {
        const ok = value === undefined || SUPPORTED_LANGS.includes(value as Lang) || (field === 'input_language' && value === 'auto');
        if (!ok) return json(422, errorEnvelope('INVALID_INPUT', `Unsupported ${field}.`));
      }
      if (opts.analyze) return opts.analyze(route, text);
      const rl = (requested ?? 'en') as Lang;
      const rendered = opts.renderedLanguage ?? rl;
      const status = opts.translationStatus ?? (rendered !== rl ? 'fallback' : rl === 'en' ? 'reviewed' : 'unreviewed');
      return json(200, analysisFor(text.includes('registration fee') ? text : SCAM_TEXT, {
        language: languageBlock({ response_language: rl, rendered_language: rendered, translation_status: status,
          input_language: reqBody.input_language ?? 'auto' }),
      }));
    }
    if (path.endsWith('/analyze/url')) {
      const u = (JSON.parse(req.postData() ?? '{}') as { url?: string }).url ?? '';
      if (!/^https?:\/\//i.test(u)) return json(400, errorEnvelope('INVALID_URL', 'Please enter a valid web address starting with http:// or https://.'));
      return json(200, analysisFor(SCAM_TEXT, { primary_category: 'phishing_credentials' }));
    }
    if (path.endsWith('/analyze/image')) {
      const body = req.postDataBuffer();
      const isPng = !!body && body.includes(Buffer.from([0x89, 0x50, 0x4e, 0x47]));
      if (!isPng) return json(415, errorEnvelope('UNSUPPORTED_MEDIA_TYPE', 'This file is not a supported image (PNG, JPEG or WebP).'));
      return json(200, analysisFor(SCAM_TEXT, { extraction: { method: 'ocr_gemini_vision', complete: true, text: SCAM_TEXT, truncated: false, notes: [] } }));
    }
    if (path.endsWith('/coach/plan')) {
      const cb = JSON.parse(req.postData() ?? '{}') as { situation?: string; response_language?: string; language?: string };
      const situation = cb.situation ?? 'unsure';
      const planLang = (cb.response_language ?? cb.language ?? 'en') as Lang;
      return json(200, {
        translation_status: planLang === 'en' ? 'reviewed' : 'unreviewed',
        situation, urgent_first: SITUATION_URGENT[situation] ?? 'Stop contact and verify through official channels.',
        steps: [
          { priority: 'now', title: 'Contact your bank', description: 'Use the number on your card or the official app.' },
          { priority: 'now', title: 'Do not share any more codes', description: 'No genuine organisation asks for your OTP.' },
          { priority: 'next', title: 'Change passwords from a trusted device', description: 'Start with email and banking.' },
        ],
        do_not: ['Do not share more OTPs', 'Do not pay anything to “recover” money'],
        preserve_evidence: ['Keep the message and transaction reference'], resources: [],
        disclaimer: 'Guidance varies by country and provider. We cannot guarantee recovery of money.', language: planLang,
      });
    }
    if (path.endsWith('/family/summary')) {
      const fl = ((JSON.parse(req.postData() ?? '{}') as { language?: string }).language ?? 'en') as Lang;
      return json(200, { text: 'Careful: a message asked for money first. Do not pay. [number removed]', masked: true, language: fl, translation_status: fl === 'en' ? 'reviewed' : 'unreviewed' });
    }
    // scenarios/radar: let the frontend's bundled static JSON handle them in mock mode
    return json(404, errorEnvelope('NOT_FOUND', 'Not found'));
  });
}

/** Convenience for specs that need a custom analyze response (e.g. a specific translation_status). */
export function fulfillJson(route: Route, status: number, body: unknown): Promise<void> {
  return route.fulfill({ status, contentType: 'application/json', headers: { 'x-request-id': 'req_mock_001' }, body: JSON.stringify(body) });
}

/** Analyze calls recorded by mockApi, with parsed bodies. */
export function analyzeBodies(): Record<string, unknown>[] {
  return apiCalls.filter((c) => c.url.includes('/analyze/') && c.body).map((c) => {
    try { return JSON.parse(c.body) as Record<string, unknown>; } catch { return {}; }
  });
}
