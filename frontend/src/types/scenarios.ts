import { z } from 'zod';
import { CategorySchema } from './api';

/** Data-driven ScamScene schema (contract §5 / plan §10.1). */
export const ClueSchema = z.object({
  id: z.string(),
  evidence_id: z.string(),
  excerpt: z.string(),
  category: CategorySchema,
  title: z.string(),
  explanation: z.string(),
});

export const EvidenceItemSchema = z.object({
  id: z.string(),
  type: z.enum(['message', 'profile', 'payment_request', 'website', 'email_header', 'offer']),
  title: z.string(),
  content: z.string(),
  clue_ids: z.array(z.string()),
});

export const ChoiceSchema = z.object({
  id: z.string(),
  label: z.string(),
  classification: z.enum(['safe', 'unsafe', 'partial']),
  feedback: z.string(),
});

export const StageSchema = z.object({
  stage: z.string(),
  title: z.string(),
  description: z.string(),
  clue_ids: z.array(z.string()),
});

export const ScenarioSchema = z.object({
  id: z.string(),
  title: z.string(),
  category: z.string(),
  difficulty: z.enum(['beginner', 'intermediate', 'advanced']),
  estimated_minutes: z.number(),
  briefing: z.string(),
  learning_objectives: z.array(z.string()),
  fictional_disclaimer: z.string(),
  evidence_items: z.array(EvidenceItemSchema),
  clues: z.array(ClueSchema),
  hints: z.array(z.string()),
  choices: z.array(ChoiceSchema),
  stages: z.array(StageSchema),
  final_debrief: z.object({
    explanation: z.string(),
    safest_actions: z.array(z.string()),
    takeaway: z.string(),
  }),
  tags: z.array(z.string()),
  language: z.string(),
  version: z.string(),
});

export type Scenario = z.infer<typeof ScenarioSchema>;
export type Clue = z.infer<typeof ClueSchema>;
export type EvidenceItem = z.infer<typeof EvidenceItemSchema>;
export type Choice = z.infer<typeof ChoiceSchema>;
