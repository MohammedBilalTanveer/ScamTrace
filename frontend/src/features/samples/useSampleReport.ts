import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { useUiLanguage } from '../../i18n/useLocale';
import { reviewedUiLanguages } from '../../i18n/config';
import { toCodePoints } from '../../lib/text';
import type { SampleCase } from '../../data/samples';
import type { AnalysisResponse, Finding, RecommendedAction } from '../../types/api';

/** Code point offset of `quote` in `text` (the sample data guarantees it is present). */
function codePointRange(text: string, quote: string): { start: number | null; end: number | null } {
  const at = text.indexOf(quote);
  if (at < 0) return { start: null, end: null };
  const start = toCodePoints(text.slice(0, at)).length;
  return { start, end: start + toCodePoints(quote).length };
}

/**
 * Builds a complete, schema-shaped report for a fictional sample from bundled data and the
 * current UI language. No network or AI call is involved, and the engine block says so.
 */
export function useSampleReport(): (sample: SampleCase) => AnalysisResponse {
  const { t } = useTranslation('home');
  const lng = useUiLanguage();

  return useCallback(
    (sample: SampleCase): AnalysisResponse => {
      const id = sample.id;
      const findings: Finding[] = sample.findings.map((f) => ({
        id: `${id}_${f.id}`,
        category: f.category,
        severity: f.severity,
        confidence: f.confidence,
        title: t(`samples.${id}.findings.${f.id}.title`),
        explanation: t(`samples.${id}.findings.${f.id}.explanation`),
        recommended_action: t(`samples.${id}.findings.${f.id}.action`),
        source: 'rule_engine',
        evidence: { quote: f.quote, ...codePointRange(sample.text, f.quote), source: 'user_text' },
      }));
      const actions: RecommendedAction[] = (['now', 'next', 'later'] as const).map((p) => ({
        priority: p,
        title: t(`samples.${id}.actions.${p}.title`),
        description: t(`samples.${id}.actions.${p}.description`),
      }));
      return {
        analysis_id: `sample_${id}`,
        status: 'completed',
        verdict: sample.verdict,
        risk_score: sample.score,
        risk_label: t(`samples.${id}.title`),
        confidence: sample.confidence,
        primary_category: sample.scamType,
        secondary_categories: [...new Set(sample.findings.map((f) => f.category))],
        summary: t(`samples.${id}.summary`),
        findings,
        scam_dna: sample.stages.map((s) => ({
          stage: s.stage,
          title: t(`sampleStages.${s.stage}.title`),
          description: t(`sampleStages.${s.stage}.description`),
          finding_ids: s.findingIds.map((fid) => `${id}_${fid}`),
          certainty: s.certainty,
        })),
        url_assessment: null,
        extraction: {
          method: 'direct_text',
          complete: true,
          text: sample.text,
          truncated: false,
          notes: [],
        },
        intelligence: {
          provider: 'none',
          status: 'not_requested',
          checked_at: null,
          disclosure: null,
        },
        recommended_actions: actions,
        limitations: [t('sampleLimitation')],
        engine: {
          mode: 'degraded_demo',
          llm_used: false,
          rules_version: 'sample',
          notes: [t('sampleLimitation')],
        },
        score_disclaimer: t('sampleDisclaimer'),
        created_at: '2026-12-06T00:00:00Z',
        language: {
          detected: 'en',
          detection_confidence: 'high',
          input_language: 'auto',
          effective_input_language: 'en',
          response_language: lng,
          rendered_language: lng,
          translation_status: reviewedUiLanguages.includes(lng) ? 'reviewed' : 'unreviewed',
          notes: [],
        },
      };
    },
    [t, lng],
  );
}
