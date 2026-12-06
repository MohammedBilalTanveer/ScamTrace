import { scenarios } from './index';
import { initialScene, sceneReducer, splitContent } from '../../features/scam-scene/sceneState';

describe('scenario data', () => {
  it('has at least three scenarios with required structure', () => {
    expect(scenarios.length).toBeGreaterThanOrEqual(3);
    for (const s of scenarios) {
      expect(s.evidence_items.length).toBeGreaterThanOrEqual(4);
      expect(s.choices.some((c) => c.classification === 'safe')).toBe(true);
      expect(s.hints.length).toBeGreaterThan(0);
    }
  });

  it('every clue excerpt appears verbatim in its evidence and links resolve', () => {
    for (const s of scenarios) {
      const clueIds = new Set(s.clues.map((c) => c.id));
      for (const c of s.clues) {
        const item = s.evidence_items.find((e) => e.id === c.evidence_id);
        expect(item, `${s.id}/${c.id} evidence`).toBeDefined();
        expect(item!.content.includes(c.excerpt), `${s.id}/${c.id} excerpt`).toBe(true);
      }
      for (const e of s.evidence_items)
        for (const id of e.clue_ids) expect(clueIds.has(id)).toBe(true);
      for (const st of s.stages) for (const id of st.clue_ids) expect(clueIds.has(id)).toBe(true);
    }
  });

  it('only uses reserved example domains', () => {
    const text = JSON.stringify(scenarios);
    const hosts =
      text.match(/[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|in|co|io|xyz|info)\b/gi) ?? [];
    expect(hosts).toEqual([]);
  });
});

describe('scene state', () => {
  const s = scenarios[0]!;
  it('tracks clues without duplicates and caps hints', () => {
    let st = sceneReducer(initialScene, { type: 'inspect', clueId: 'a' });
    st = sceneReducer(st, { type: 'inspect', clueId: 'a' });
    expect(st.foundClues).toEqual(['a']);
    for (let i = 0; i < 9; i++) st = sceneReducer(st, { type: 'hint', max: 3 });
    expect(st.hintsShown).toBe(3);
  });

  it('allows safe recovery after an unsafe choice', () => {
    const unsafe = s.choices.find((c) => c.classification === 'unsafe')!;
    const safe = s.choices.find((c) => c.classification === 'safe')!;
    let st = sceneReducer(initialScene, { type: 'choose', choice: unsafe });
    expect(st.resolved).toBe(false);
    st = sceneReducer(st, { type: 'retry' });
    st = sceneReducer(st, { type: 'choose', choice: safe });
    expect(st.resolved).toBe(true);
    expect(sceneReducer(st, { type: 'reset' })).toEqual(initialScene);
  });

  it('splits content around clue excerpts', () => {
    const parts = splitContent('abc XYZ def', [{ id: 'c', excerpt: 'XYZ' }]);
    expect(parts).toEqual([{ text: 'abc ' }, { text: 'XYZ', clueId: 'c' }, { text: ' def' }]);
  });
});
