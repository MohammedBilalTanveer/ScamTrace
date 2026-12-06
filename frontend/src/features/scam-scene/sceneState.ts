import type { Choice, Scenario } from '../../types/scenarios';

export interface SceneState {
  foundClues: string[];
  hintsShown: number;
  /** Last choice made. */
  choiceId: string | null;
  /** True once a safe choice has been made: the case moves on to the debrief. */
  resolved: boolean;
}

export type SceneAction =
  | { type: 'inspect'; clueId: string }
  | { type: 'hint'; max: number }
  | { type: 'choose'; choice: Choice }
  | { type: 'retry' }
  | { type: 'reset' };

export const initialScene: SceneState = {
  foundClues: [],
  hintsShown: 0,
  choiceId: null,
  resolved: false,
};

export function sceneReducer(state: SceneState, action: SceneAction): SceneState {
  switch (action.type) {
    case 'inspect':
      return state.foundClues.includes(action.clueId)
        ? state
        : { ...state, foundClues: [...state.foundClues, action.clueId] };
    case 'hint':
      return { ...state, hintsShown: Math.min(state.hintsShown + 1, action.max) };
    case 'choose':
      // Unsafe or partial choices explain the danger and allow a safe recovery.
      return {
        ...state,
        choiceId: action.choice.id,
        resolved: action.choice.classification === 'safe',
      };
    case 'retry':
      return { ...state, choiceId: null };
    case 'reset':
      return initialScene;
  }
}

export function missedClues(scenario: Scenario, state: SceneState) {
  return scenario.clues.filter((c) => !state.foundClues.includes(c.id));
}

/** Splits evidence content around clue excerpts so clues render inline as controls. */
export type ContentPart = { text: string; clueId?: string };

export function splitContent(
  content: string,
  clues: { id: string; excerpt: string }[],
): ContentPart[] {
  const hits = clues
    .map((c) => ({ id: c.id, at: content.indexOf(c.excerpt), len: c.excerpt.length }))
    .filter((h) => h.at >= 0)
    .sort((a, b) => a.at - b.at);
  const parts: ContentPart[] = [];
  let cursor = 0;
  for (const h of hits) {
    if (h.at < cursor) continue; // overlapping clue: skip (still listed in the clue list)
    if (h.at > cursor) parts.push({ text: content.slice(cursor, h.at) });
    parts.push({ text: content.slice(h.at, h.at + h.len), clueId: h.id });
    cursor = h.at + h.len;
  }
  if (cursor < content.length) parts.push({ text: content.slice(cursor) });
  return parts;
}
