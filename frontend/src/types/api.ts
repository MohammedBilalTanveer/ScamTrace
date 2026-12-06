/**
 * API contract v1 (docs/API_CONTRACT.md) as zod schemas. Types are inferred so that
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

export const languages = ['en', 'hi', 'te', 'ta', 'bn', 'mr'] as const;

export const CategorySchema = z.enum(categories);
export const ScamTypeSchema = z.enum(scamTypes);
export const SituationSchema = z.enum(situations);
export const LanguageSchema = z.enum(languages);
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
  method: z.enum(['direct_text', 'ocr_gemini_vision', 'email_parse', 'url_only']),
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
  }),
  features: z.record(z.boolean()),
  languages: z.array(z.string()),
  rules_version: z.string(),
  privacy: z.object({ stores_content: z.boolean(), notice: z.string() }),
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
});

export const FamilySummarySchema = z.object({
  text: z.string(),
  masked: z.boolean(),
  language: LanguageSchema,
  translation_note: z.string().nullish(),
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
export type Confidence = z.infer<typeof ConfidenceSchema>;
export type Severity = z.infer<typeof SeveritySchema>;
export type Verdict = z.infer<typeof VerdictSchema>;
export type Evidence = z.infer<typeof EvidenceSchema>;
export type Finding = z.infer<typeof FindingSchema>;
export type ScamStage = z.infer<typeof ScamStageSchema>;
export type UrlAssessment = z.infer<typeof UrlAssessmentSchema>;
export type AnalysisResponse = z.infer<typeof AnalysisResponseSchema>;
export type Meta = z.infer<typeof MetaSchema>;
export type SafetyPlan = z.infer<typeof SafetyPlanSchema>;
export type FamilySummary = z.infer<typeof FamilySummarySchema>;
export type RecommendedAction = z.infer<typeof RecommendedActionSchema>;
