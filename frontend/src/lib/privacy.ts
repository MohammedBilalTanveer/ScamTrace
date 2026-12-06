/** Client-side masking for Family Relay previews. Defence in depth: the backend also masks. */
const rules: [RegExp, string][] = [
  [/\bhttps?:\/\/[^\s<>"')]+/gi, '[link removed]'],
  [/\bwww\.[^\s<>"')]+/gi, '[link removed]'],
  [/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[email hidden]'],
  [/\b[\w.-]{2,}@[a-z]{2,}\b/gi, '[payment ID hidden]'],
  // \p{Nd} covers every script's digits (०-९, ೦-೯, …), not only ASCII 0-9.
  [/(?:\+?\p{Nd}{1,3}[\s-]?)?(?:\p{Nd}[\s-]?){10,13}(?!\p{Nd})/gu, '[number hidden]'],
  // 4-8 digit codes, also typed with separators: "4829", "4 8 2 9", "482 913", "೪೮೨-೯೧೩".
  [/(?<!\p{Nd})\p{Nd}(?:[\s.-]?\p{Nd}){3,7}(?!\p{Nd})/gu, '[code hidden]'],
];

export function maskSensitive(text: string): string {
  return rules.reduce((acc, [pattern, replacement]) => acc.replace(pattern, replacement), text);
}
