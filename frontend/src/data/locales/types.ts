import type { Situation } from '../../types/api';

export interface LocalizedPlan {
  urgent_first: string;
  steps: { priority: 'now' | 'next' | 'later'; title: string; description: string }[];
  do_not: string[];
  preserve_evidence: string[];
}

export interface LocaleContent {
  code: 'hi' | 'kn';
  reviewed: false; // AI-drafted; not native-speaker reviewed
  coach: {
    situationLabels: Record<Situation, string>;
    disclaimer: string;
    plans: Record<Situation, LocalizedPlan>;
  };
  labCards: {
    id: string;
    message: string;
    answer: 'suspicious' | 'verify' | 'fine';
    why: string;
  }[];
  patterns: { id: string; title: string; tactics: string[]; example: string; protect: string }[];
  scenarios: unknown[];
}
