import { situations, type Situation } from '../../types/api';
import { ScenarioSchema, type Scenario } from '../../types/scenarios';
import { offlinePlan, situationOptions } from '../coach';
import { labCards } from '../lab';
import { patterns } from '../patterns';
import { scenarios as englishScenarios } from '../scenarios';
import { content as hi } from './hi';
import { content as kn } from './kn';
import type { LocaleContent, LocalizedPlan } from './types';

interface RawClue {
  id: string;
  evidence_id: string;
  excerpt: string;
  start: number;
  end: number;
}

const scriptRanges: Record<LocaleContent['code'], RegExp> = {
  hi: /[ऀ-ॿ]/,
  kn: /[ಀ-೿]/,
};

/** Domains/emails/URLs on reserved fictional TLDs, and numbers (incl. 555-0100, 4,000). */
const PROTECTED_TOKEN =
  /[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:example|invalid)(?:\/[\w/-]*)?|\d+(?:[.,-]\d+)*/gi;

const tokens = (s: string) => s.match(PROTECTED_TOKEN) ?? [];
const cp = (s: string) => Array.from(s);

/** Human-readable strings of a scenario in a fixed order (same order for every language). */
function scenarioTexts(s: Scenario): string[] {
  return [
    s.title,
    s.category,
    s.briefing,
    ...s.learning_objectives,
    s.fictional_disclaimer,
    ...s.evidence_items.flatMap((e) => [e.title, e.content]),
    ...s.clues.flatMap((c) => [c.title, c.explanation]),
    ...s.hints,
    ...s.choices.flatMap((c) => [c.label, c.feedback]),
    ...s.stages.flatMap((st) => [st.title, st.description]),
    s.final_debrief.explanation,
    ...s.final_debrief.safest_actions,
    s.final_debrief.takeaway,
  ];
}

/** Structural skeleton: everything except translatable text. */
function scenarioSkeleton(s: Scenario) {
  return {
    id: s.id,
    difficulty: s.difficulty,
    estimated_minutes: s.estimated_minutes,
    objectives: s.learning_objectives.length,
    hints: s.hints.length,
    evidence: s.evidence_items.map((e) => ({ id: e.id, type: e.type, clue_ids: e.clue_ids })),
    clues: s.clues.map((c) => ({ id: c.id, evidence_id: c.evidence_id, category: c.category })),
    choices: s.choices.map((c) => ({ id: c.id, classification: c.classification })),
    stages: s.stages.map((st) => ({ stage: st.stage, clue_ids: st.clue_ids })),
    safest_actions: s.final_debrief.safest_actions.length,
    tags: s.tags,
    version: s.version,
  };
}

function coachTexts(c: LocaleContent['coach']): string[] {
  return [
    ...situations.map((s) => c.situationLabels[s]),
    c.disclaimer,
    ...situations.flatMap((s) => {
      const p = c.plans[s];
      return [
        p.urgent_first,
        ...p.steps.flatMap((st) => [st.title, st.description]),
        ...p.do_not,
        ...p.preserve_evidence,
      ];
    }),
  ];
}

const englishLabels = {} as Record<Situation, string>;
const englishPlans = {} as Record<Situation, LocalizedPlan>;
for (const o of situationOptions) englishLabels[o.value] = o.label;
for (const s of situations) englishPlans[s] = offlinePlan(s);
const englishCoach: LocaleContent['coach'] = {
  situationLabels: englishLabels,
  disclaimer: offlinePlan('unsure').disclaimer,
  plans: englishPlans,
};

const labTexts = (cards: LocaleContent['labCards']) => cards.flatMap((c) => [c.message, c.why]);
const patternTexts = (ps: LocaleContent['patterns']) =>
  ps.flatMap((p) => [p.title, ...p.tactics, p.example, p.protect]);

describe.each([hi, kn])('locale $code', (locale) => {
  const parsed = locale.scenarios.map((s) => ScenarioSchema.parse(s));
  const byId = (id: string) => parsed.find((s) => s.id === id)!;

  it('is marked as not reviewed', () => {
    expect(locale.reviewed).toBe(false);
  });

  it('validates every scenario with ScenarioSchema and sets language', () => {
    expect(parsed).toHaveLength(englishScenarios.length);
    for (const s of parsed) expect(s.language).toBe(locale.code);
  });

  it('matches English scenario ids and structure', () => {
    expect(parsed.map((s) => s.id).sort()).toEqual(englishScenarios.map((s) => s.id).sort());
    for (const en of englishScenarios) {
      expect(scenarioSkeleton(byId(en.id))).toEqual(scenarioSkeleton(en));
    }
  });

  it('has exact code-point clue offsets', () => {
    for (const raw of locale.scenarios as {
      id: string;
      evidence_items: { id: string; content: string }[];
      clues: RawClue[];
    }[]) {
      for (const c of raw.clues) {
        const item = raw.evidence_items.find((e) => e.id === c.evidence_id);
        expect(item, `${raw.id}/${c.id} evidence`).toBeDefined();
        const content = item!.content;
        expect(Number.isInteger(c.start) && Number.isInteger(c.end), `${raw.id}/${c.id}`).toBe(
          true,
        );
        expect(cp(content).slice(c.start, c.end).join(''), `${raw.id}/${c.id} offsets`).toBe(
          c.excerpt,
        );
        expect(c.end - c.start).toBe(cp(c.excerpt).length);
        expect(content.includes(c.excerpt)).toBe(true);
      }
    }
  });

  it('matches English lab cards (ids and answers) and pattern ids', () => {
    expect(locale.labCards.map((c) => [c.id, c.answer])).toEqual(
      labCards.map((c) => [c.id, c.answer]),
    );
    expect(locale.patterns.map((p) => [p.id, p.tactics.length])).toEqual(
      patterns.map((p) => [p.id, p.tactics.length]),
    );
  });

  it('covers all 9 situations with the same steps and priorities as offlinePlan', () => {
    expect(situations).toHaveLength(9);
    expect(Object.keys(locale.coach.situationLabels).sort()).toEqual([...situations].sort());
    expect(Object.keys(locale.coach.plans).sort()).toEqual([...situations].sort());
    for (const s of situations) {
      const en = offlinePlan(s);
      const tr = locale.coach.plans[s];
      expect(
        tr.steps.map((st) => st.priority),
        s,
      ).toEqual(en.steps.map((st) => st.priority));
      expect(tr.do_not).toHaveLength(en.do_not.length);
      expect(tr.preserve_evidence).toHaveLength(en.preserve_evidence.length);
    }
  });

  const pairs = (): [string, string[], string[]][] => [
    ['coach', coachTexts(englishCoach), coachTexts(locale.coach)],
    ['lab', labTexts(labCards), labTexts(locale.labCards)],
    ['patterns', patternTexts(patterns), patternTexts(locale.patterns)],
    ...englishScenarios.map(
      (en) =>
        [`scenario ${en.id}`, scenarioTexts(en), scenarioTexts(byId(en.id))] as [
          string,
          string[],
          string[],
        ],
    ),
  ];

  it('keeps every URL, domain, email and number from English unchanged', () => {
    for (const [name, en, tr] of pairs()) {
      expect(tr, name).toHaveLength(en.length);
      en.forEach((source, i) => {
        for (const tok of tokens(source)) {
          expect(tr[i], `${name}[${i}] must contain "${tok}"`).toContain(tok);
        }
      });
    }
    // Clue excerpts that are protected tokens (e.g. a lookalike domain) stay verbatim.
    for (const en of englishScenarios) {
      const tr = byId(en.id);
      en.clues.forEach((c, i) => {
        for (const tok of tokens(c.excerpt)) expect(tr.clues[i]!.excerpt).toContain(tok);
      });
    }
  });

  it('has non-empty strings written in the target script', () => {
    const re = scriptRanges[locale.code];
    for (const [name, , tr] of pairs()) {
      tr.forEach((text, i) => {
        expect(text.trim().length, `${name}[${i}] empty`).toBeGreaterThan(0);
        expect(re.test(text), `${name}[${i}] lacks ${locale.code} script: ${text}`).toBe(true);
      });
    }
    // Excerpts must be non-empty; they are substrings of content (checked above), so a
    // URL-only excerpt such as a lookalike domain is allowed to contain no native script.
    for (const s of parsed)
      for (const c of s.clues) expect(c.excerpt.trim().length).toBeGreaterThan(0);
  });
});
