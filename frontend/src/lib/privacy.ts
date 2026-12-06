/** Client-side masking for Family Relay previews. Defence in depth: the backend also masks. */
const rules: [RegExp, string][] = [
  [/\bhttps?:\/\/[^\s<>"')]+/gi, '[link removed]'],
  [/\bwww\.[^\s<>"')]+/gi, '[link removed]'],
  [/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[email hidden]'],
  [/\b[\w.-]{2,}@[a-z]{2,}\b/gi, '[payment ID hidden]'],
  [/(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){10,13}\b/g, '[number hidden]'],
  [/\b\d{4,8}\b/g, '[code hidden]'],
];

export function maskSensitive(text: string): string {
  return rules.reduce((acc, [pattern, replacement]) => acc.replace(pattern, replacement), text);
}
