/**
 * Localised learning content (ScamScene, Awareness Lab, Scam Radar, offline Coach plans).
 *
 * English is the source of truth and lives in the existing modules. Hindi and Kannada are
 * loaded on demand from `./locales/<code>/index.ts` (a separate chunk per language) and
 * validated at runtime. Anything missing or invalid falls back to the English item, and the
 * item keeps `lang: 'en'` so the page can say so and set the right `lang` attribute.
 */
import { z } from 'zod';
import { RecommendedActionSchema, SituationSchema, situations, type Situation } from '../types/api';
import { ScenarioSchema, type Scenario } from '../types/scenarios';
import { offlinePlan, situationOptions } from './coach';
import { labCards as enLabCards, type LabCard } from './lab';
import { patterns as enPatterns, type Pattern } from './patterns';
import { scenarios as enScenarios } from './scenarios';

export type ContentLanguage = 'en' | 'hi' | 'kn';
/** Every item carries the language its text is actually written in. */
export type Localized<T> = T & { lang: ContentLanguage };

export interface CoachPlanText {
  urgent_first: string;
  steps: z.infer<typeof RecommendedActionSchema>[];
  do_not: string[];
  preserve_evidence: string[];
}

export interface LearningContent {
  /** Language that was requested. */
  language: ContentLanguage;
  /** none: fully localised; partial: some items in English; full: everything in English. */
  fallback: 'none' | 'partial' | 'full';
  labCards: Localized<LabCard>[];
  patterns: Localized<Pattern>[];
  scenarios: Localized<Scenario>[];
  coach: {
    situationLabels: Record<Situation, Localized<{ text: string }>>;
    disclaimer: Localized<{ text: string }>;
    plans: Record<Situation, Localized<CoachPlanText>>;
  };
}

/* ---------- runtime schema for a locale module (mirrors locales/types.ts LocaleContent) ---------- */
const LocalizedPlanSchema = z.object({
  urgent_first: z.string().min(1),
  steps: z.array(RecommendedActionSchema).min(1),
  do_not: z.array(z.string()),
  preserve_evidence: z.array(z.string()),
});

const LocaleContentSchema = z.object({
  code: z.enum(['hi', 'kn']),
  reviewed: z.boolean(),
  coach: z.object({
    situationLabels: z.record(SituationSchema, z.string().min(1)).optional(),
    disclaimer: z.string().optional(),
    plans: z.record(SituationSchema, z.unknown()).optional(),
  }),
  labCards: z.array(
    z.object({
      id: z.string(),
      message: z.string().min(1),
      answer: z.enum(['suspicious', 'verify', 'fine']),
      why: z.string().min(1),
    }),
  ),
  patterns: z.array(
    z.object({
      id: z.string(),
      title: z.string().min(1),
      tactics: z.array(z.string()),
      example: z.string().min(1),
      protect: z.string().min(1),
    }),
  ),
  scenarios: z.array(z.unknown()),
});
type LocaleModuleContent = z.infer<typeof LocaleContentSchema>;

/* ---------- English (synchronous) ---------- */
function englishContent(
  language: ContentLanguage,
  fallback: LearningContent['fallback'],
): LearningContent {
  const en = <T extends object>(item: T): Localized<T> => ({ ...item, lang: 'en' });
  const labels = Object.fromEntries(
    situationOptions.map((o) => [o.value, en({ text: o.label })]),
  ) as Record<Situation, Localized<{ text: string }>>;
  const plans = Object.fromEntries(
    situations.map((s) => {
      const p = offlinePlan(s);
      return [
        s,
        en({
          urgent_first: p.urgent_first,
          steps: p.steps,
          do_not: p.do_not,
          preserve_evidence: p.preserve_evidence,
        }),
      ];
    }),
  ) as Record<Situation, Localized<CoachPlanText>>;
  return {
    language,
    fallback,
    labCards: enLabCards.map(en),
    patterns: enPatterns.map(en),
    scenarios: enScenarios.map(en),
    coach: {
      situationLabels: labels,
      disclaimer: en({ text: offlinePlan('unsure').disclaimer }),
      plans,
    },
  };
}

export const englishLearningContent = englishContent('en', 'none');

/** A translated scenario is only used if it parses and every clue excerpt can be found. */
function validScenario(raw: unknown): Scenario | null {
  const parsed = ScenarioSchema.safeParse(raw);
  if (!parsed.success) return null;
  const s = parsed.data;
  const ok = s.clues.every((c) =>
    s.evidence_items.find((e) => e.id === c.evidence_id)?.content.includes(c.excerpt),
  );
  return ok ? s : null;
}

/** Merges a locale module over English, item by item. Exported for tests. */
export function mergeLocale(code: 'hi' | 'kn', mod: LocaleModuleContent): LearningContent {
  const base = englishContent(code, 'none');
  let missing = 0;
  const pick = <T extends object>(found: T | undefined, english: Localized<T>): Localized<T> => {
    if (found) return { ...found, lang: code };
    missing++;
    return english;
  };

  const labCards = base.labCards.map((en) => {
    const tr = mod.labCards.find((c) => c.id === en.id);
    // The English answer stays authoritative for scoring.
    return pick(tr && { ...en, message: tr.message, why: tr.why }, en);
  });
  const patterns = base.patterns.map((en) =>
    pick(
      mod.patterns.find((p) => p.id === en.id),
      en,
    ),
  );
  const translatedScenarios = mod.scenarios.map(validScenario).filter((s): s is Scenario => !!s);
  const scenarios = base.scenarios.map((en) =>
    pick(
      translatedScenarios.find((s) => s.id === en.id),
      en,
    ),
  );

  const labels = { ...base.coach.situationLabels };
  const plans = { ...base.coach.plans };
  for (const s of situations) {
    const label = mod.coach.situationLabels?.[s];
    labels[s] = pick(label ? { text: label } : undefined, base.coach.situationLabels[s]);
    const plan = LocalizedPlanSchema.safeParse(mod.coach.plans?.[s]);
    plans[s] = pick(plan.success ? plan.data : undefined, base.coach.plans[s]);
  }
  const disclaimer = pick(
    mod.coach.disclaimer ? { text: mod.coach.disclaimer } : undefined,
    base.coach.disclaimer,
  );

  return {
    ...base,
    fallback: missing === 0 ? 'none' : 'partial',
    labCards,
    patterns,
    scenarios,
    coach: { situationLabels: labels, disclaimer, plans },
  };
}

/* ---------- lazy loading ---------- */
// import.meta.glob compiles even before any locale folder exists and gives one chunk each.
const localeModules = import.meta.glob<{ content: unknown }>('./locales/*/index.ts');
const cache = new Map<ContentLanguage, Promise<LearningContent>>();

export function loadLearningContent(language: ContentLanguage): Promise<LearningContent> {
  if (language === 'en') return Promise.resolve(englishLearningContent);
  const hit = cache.get(language);
  if (hit) return hit;
  const loader = localeModules[`./locales/${language}/index.ts`];
  const promise = (loader ? loader() : Promise.reject(new Error('missing')))
    .then((mod) => {
      const parsed = LocaleContentSchema.safeParse(mod.content);
      if (!parsed.success || parsed.data.code !== language) throw new Error('invalid');
      return mergeLocale(language, parsed.data);
    })
    .catch(() => englishContent(language, 'full'));
  cache.set(language, promise);
  return promise;
}
