/**
 * Typed mock fixtures used only when VITE_USE_MOCKS=true. They are clearly labelled as demo
 * output (engine.mode = "degraded_demo", llm_used = false) and never pretend to be live AI.
 */
import { offlinePlan } from '../data/coach';
import { maskSensitive } from './privacy';
import { toCodePoints } from './text';
import { defaultLimits } from './config';
import type {
  AnalysisResponse,
  Category,
  FamilySummary,
  Finding,
  Meta,
  SafetyPlan,
  Situation,
} from '../types/api';
import type { FamilySummaryRequest } from './api-client';

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export async function meta(): Promise<Meta> {
  await delay(50);
  return {
    version: 'mock',
    mode: 'degraded_demo',
    input_modes: ['text', 'url', 'image', 'email'],
    limits: defaultLimits,
    features: { llm: false, url_intel: false, ocr: false, email_file: false },
    languages: ['en'],
    rules_version: 'mock-0',
    privacy: { stores_content: false, notice: 'Mock mode: nothing is sent anywhere.' },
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
  };
}

export async function coachPlan(situation: Situation): Promise<SafetyPlan> {
  await delay(100);
  return offlinePlan(situation);
}

export async function familySummary(req: FamilySummaryRequest): Promise<FamilySummary> {
  await delay(100);
  return {
    text: maskSensitive(req.summary),
    masked: true,
    language: 'en',
    translation_note: req.language === 'en' ? null : 'Translation is not available in mock mode.',
  };
}
