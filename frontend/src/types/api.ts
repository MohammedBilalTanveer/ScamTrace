/**
 * API contract v1.1 (docs/API_CONTRACT.md, multilingual extension §8) as zod schemas.
 * Every v1.1 field is optional-with-default so a v1 backend response still parses. Types are inferred so that
 * runtime validation and static types cannot drift apart.
 */
import { z } from 'zod';

export const categories = [
  'urgency_pressure',
  'fear_or_threat',
  'authority_impersonation',
  'brand_impersonation',
  'scarcity_pressure',
  'unrealistic_reward',
  'upfront_payment',
  'credential_harvesting',
  'otp_harvesting',
  'suspicious_payment_method',
  'remote_access_request',
  'secrecy_or_isolation',
  'unverified_identity',
  'lookalike_domain',
  'suspicious_redirect_or_shortener',
  'malicious_reputation_match',
  'unexpected_attachment_or_download',
  'social_engineering',
] as const;

export const scamTypes = [
  'phishing_credentials',
  'banking_kyc',
  'upi_payment',
  'fake_job_offer',
  'investment_scam',
  'authority_impersonation',
  'fake_delivery',
  'tech_support_remote_access',
  'romance_social',
  'lottery_reward',
  'other',
  'none_detected',
] as const;

export const situations = [
  'received_only',
  'clicked_nothing_entered',
  'entered_password',
  'shared_otp',
  'shared_bank_card_upi',
  'paid_money',
  'installed_app_remote_access',
  'shared_identity_info',
  'unsure',
] as const;

/** Product/response languages (contract §8.2). */
export const languages = ['en', 'hi', 'kn', 'ta', 'te', 'bn', 'mr', 'hi-Latn'] as const;
export const translationStatuses = [
  'reviewed',
  'unreviewed',
  'ai_assisted',
  'partial',
  'fallback',
] as const;

export const CategorySchema = z.enum(categories);
export const ScamTypeSchema = z.enum(scamTypes);
export const SituationSchema = z.enum(situations);
export const LanguageSchema = z.enum(languages);
export const InputLanguageSchema = z.union([z.literal('auto'), LanguageSchema]);
export const DetectedLanguageSchema = z.union([LanguageSchema, z.enum(['mixed', 'unknown'])]);
export const TranslationStatusSchema = z.enum(translationStatuses);
export const CatalogStatusSchema = z.enum(['reviewed', 'unreviewed', 'fallback']);
export const ConfidenceSchema = z.enum(['low', 'medium', 'high']);
export const SeveritySchema = z.enum(['low', 'medium', 'high', 'critical']);
export const VerdictSchema = z.enum([
  'high_risk',
  'suspicious',
  'some_concerns',
  'no_strong_indicators',
  'inconclusive',
]);
export const EvidenceSourceSchema = z.enum([
  'user_text',
  'ocr',
  'email_header',
  'email_body',
  'url_parser',
  'rule_engine',
  'llm_contextual',
  'threat_intelligence',
]);
export const StageNameSchema = z.enum([
  'lure',
  'trust_building',
  'pressure',
  'requested_action',
  'potential_impact',
]);
export const IntelStatusSchema = z.enum([
  'not_requested',
  'checked_no_match',
  'match',
  'unavailable',
  'timeout',
  'error',
]);

export const EvidenceSchema = z.object({
  quote: z.string(),
  start: z.number().int().nullable(),
  end: z.number().int().nullable(),
  source: EvidenceSourceSchema,
  component: z.string().nullish(),
});

export const FindingSchema = z.object({
  id: z.string(),
  category: CategorySchema,
  severity: SeveritySchema,
  confidence: ConfidenceSchema,
  title: z.string(),
  explanation: z.string(),
  evidence: EvidenceSchema.nullable(),
  recommended_action: z.string(),
  source: EvidenceSourceSchema,
});

export const ScamStageSchema = z.object({
  stage: StageNameSchema,
  title: z.string(),
  description: z.string(),
  finding_ids: z.array(z.string()),
  certainty: z.enum(['supported', 'inferred']),
});

export const UrlAssessmentSchema = z.object({
  normalized_url: z.string(),
  display_url: z.string(),
  scheme: z.string(),
  host: z.string(),
  host_ascii: z.string(),
  registered_domain: z.string().nullish(),
  is_ip_literal: z.boolean(),
  is_punycode: z.boolean(),
  is_shortener: z.boolean(),
  port: z.number().int().nullable(),
  indicators: z.array(z.string()),
});

export const ExtractionSchema = z.object({
  method: z.enum([
    'direct_text',
    'ocr_gemini_vision',
    'email_parse',
    'url_only',
    'voice_transcript',
  ]),
  complete: z.boolean(),
  text: z.string(),
  truncated: z.boolean(),
  notes: z.array(z.string()),
});

export const IntelligenceSchema = z.object({
  provider: z.string(),
  status: IntelStatusSchema,
  checked_at: z.string().nullable(),
  disclosure: z.string().nullable(),
});

export const RecommendedActionSchema = z.object({
  priority: z.enum(['now', 'next', 'later']),
  title: z.string(),
  description: z.string(),
});

/** Defaults describe a v1 (English-only) response honestly: nothing detected, English rendered. */
export const AnalysisLanguageSchema = z.object({
  detected: DetectedLanguageSchema.default('unknown'),
  detection_confidence: ConfidenceSchema.default('low'),
  input_language: InputLanguageSchema.default('auto'),
  effective_input_language: DetectedLanguageSchema.default('unknown'),
  response_language: LanguageSchema.default('en'),
  rendered_language: LanguageSchema.default('en'),
  translation_status: TranslationStatusSchema.default('reviewed'),
  notes: z.array(z.string()).default([]),
});

export const defaultAnalysisLanguage = AnalysisLanguageSchema.parse({});

export const AnalysisResponseSchema = z.object({
  analysis_id: z.string(),
  status: z.enum(['completed', 'partial', 'inconclusive']),
  verdict: VerdictSchema,
  risk_score: z.number().int().min(0).max(100).nullable(),
  risk_label: z.string(),
  confidence: ConfidenceSchema,
  primary_category: ScamTypeSchema,
  secondary_categories: z.array(CategorySchema),
  summary: z.string(),
  findings: z.array(FindingSchema),
  scam_dna: z.array(ScamStageSchema),
  url_assessment: UrlAssessmentSchema.nullable(),
  extraction: ExtractionSchema,
  intelligence: IntelligenceSchema,
  recommended_actions: z.array(RecommendedActionSchema),
  limitations: z.array(z.string()),
  engine: z.object({
    mode: z.enum(['live', 'degraded_demo']),
    llm_used: z.boolean(),
    rules_version: z.string(),
    notes: z.array(z.string()),
  }),
  score_disclaimer: z.string(),
  created_at: z.string(),
  language: AnalysisLanguageSchema.default({}),
});

export const LanguageDetailSchema = z.object({
  code: LanguageSchema,
  native_label: z.string(),
  english_label: z.string(),
  script: z.string(),
  report: CatalogStatusSchema,
  coach: CatalogStatusSchema,
  relay: CatalogStatusSchema,
  detection: z.enum(['strong', 'basic', 'none']),
  beta: z.boolean(),
});

export const MetaSchema = z.object({
  version: z.string(),
  mode: z.enum(['live', 'degraded_demo']),
  input_modes: z.array(z.string()),
  limits: z.object({
    max_text_chars: z.number().int(),
    max_upload_bytes: z.number().int(),
    max_url_chars: z.number().int(),
    image_types: z.array(z.string()),
    // v1.2 voice (contract §9.3); absent on older backends.
    max_audio_bytes: z.number().int().optional(),
    max_audio_seconds: z.number().int().optional(),
    audio_types: z.array(z.string()).optional(),
  }),
  // Flags are booleans; `llm_provider` names the provider ("gemini" | "openai" | "none"). Unknown
  // future keys of either type are accepted so a newer backend never breaks the page.
  features: z
    .object({ llm_provider: z.string().optional() })
    .catchall(z.union([z.boolean(), z.string()])),
  languages: z.array(z.string()),
  rules_version: z.string(),
  privacy: z.object({
    stores_content: z.boolean(),
    notice: z.string(),
    provider_disclosure: z.string().nullish().default(null),
    transcription_disclosure: z.string().nullish().default(null),
  }),
  language_details: z.array(LanguageDetailSchema).default([]),
  input_language_detection: z.boolean().default(false),
  report_language_mode: z.enum(['catalog', 'catalog_plus_ai']).optional(),
  provider_status: z.enum(['unconfigured', 'ok', 'cooling_down']).optional(),
  transcription_status: z.enum(['unconfigured', 'ok', 'cooling_down']).optional(),
});

/** `POST /api/v1/transcribe` (contract §9.1). */
export const TranscriptionSchema = z.object({
  request_id: z.string(),
  transcription_status: z.enum(['completed', 'empty']),
  transcript: z.string(),
  transcript_truncated: z.boolean(),
  requested_language: InputLanguageSchema,
  detected_language: DetectedLanguageSchema,
  language_source: z.enum(['detected_from_transcript', 'requested', 'provider']),
  provider: z.enum(['openai', 'gemini']),
  model: z.string(),
  audio_format: z.enum(['webm', 'ogg', 'mp4', 'wav', 'mp3']),
  duration_seconds: z.number().nullable(),
  limitations: z.array(z.string()),
});

export const ResourceSchema = z.object({
  name: z.string(),
  description: z.string(),
  url: z.string().nullish(),
  contact: z.string().nullish(),
  region: z.string(),
  source_url: z.string(),
  last_verified_at: z.string(),
});

export const SafetyPlanSchema = z.object({
  situation: SituationSchema,
  urgent_first: z.string(),
  steps: z.array(RecommendedActionSchema),
  do_not: z.array(z.string()),
  preserve_evidence: z.array(z.string()),
  resources: z.array(ResourceSchema),
  disclaimer: z.string(),
  language: LanguageSchema,
  translation_status: TranslationStatusSchema.default('reviewed'),
});

export const FamilySummarySchema = z.object({
  text: z.string(),
  masked: z.boolean(),
  language: LanguageSchema,
  translation_note: z.string().nullish(),
  translation_status: TranslationStatusSchema.default('reviewed'),
});

export const ApiErrorSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    request_id: z.string().nullish(),
    retryable: z.boolean(),
  }),
});

export type Category = z.infer<typeof CategorySchema>;
export type ScamType = z.infer<typeof ScamTypeSchema>;
export type Situation = z.infer<typeof SituationSchema>;
export type Language = z.infer<typeof LanguageSchema>;
export type InputLanguage = z.infer<typeof InputLanguageSchema>;
export type DetectedLanguage = z.infer<typeof DetectedLanguageSchema>;
export type Transcription = z.infer<typeof TranscriptionSchema>;
export type TranslationStatus = z.infer<typeof TranslationStatusSchema>;
export type AnalysisLanguage = z.infer<typeof AnalysisLanguageSchema>;
export type LanguageDetail = z.infer<typeof LanguageDetailSchema>;
export type Confidence = z.infer<typeof ConfidenceSchema>;
export type Severity = z.infer<typeof SeveritySchema>;
export type Verdict = z.infer<typeof VerdictSchema>;
export type StageName = z.infer<typeof StageNameSchema>;
export type Evidence = z.infer<typeof EvidenceSchema>;
export type Finding = z.infer<typeof FindingSchema>;
export type ScamStage = z.infer<typeof ScamStageSchema>;
export type UrlAssessment = z.infer<typeof UrlAssessmentSchema>;
export type AnalysisResponse = z.infer<typeof AnalysisResponseSchema>;
export type Meta = z.infer<typeof MetaSchema>;
export type SafetyPlan = z.infer<typeof SafetyPlanSchema>;
export type Resource = z.infer<typeof ResourceSchema>;
export type FamilySummary = z.infer<typeof FamilySummarySchema>;
export type RecommendedAction = z.infer<typeof RecommendedActionSchema>;
