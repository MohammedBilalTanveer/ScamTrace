/**
 * Offsets in the API are Unicode code point indices (not UTF-16 units),
 * so all slicing must go through code point arrays.
 */
export function toCodePoints(text: string): string[] {
  return Array.from(text);
}

export interface Segment {
  text: string;
  /** Indices into the findings list that cover this segment (empty = plain text). */
  findingIndexes: number[];
}

export interface Span {
  start: number;
  end: number;
  findingIndex: number;
}

/**
 * Splits text into segments by verified spans. Spans that are out of range, empty or do not
 * match the expected quote are ignored by `validSpans`; this function only handles geometry.
 */
export function segmentText(text: string, spans: Span[]): Segment[] {
  const cps = toCodePoints(text);
  const bounds = new Set<number>([0, cps.length]);
  for (const s of spans) {
    bounds.add(s.start);
    bounds.add(s.end);
  }
  const sorted = [...bounds].sort((a, b) => a - b);
  const segments: Segment[] = [];
  for (let i = 0; i < sorted.length - 1; i++) {
    const from = sorted[i]!;
    const to = sorted[i + 1]!;
    if (to <= from) continue;
    segments.push({
      text: cps.slice(from, to).join(''),
      findingIndexes: spans
        .filter((s) => s.start <= from && s.end >= to)
        .map((s) => s.findingIndex),
    });
  }
  return segments;
}

/** Keeps only spans whose offsets exactly reproduce the quoted evidence in the analysed text. */
export function validSpans(
  text: string,
  items: { quote: string; start: number | null; end: number | null }[],
): Span[] {
  const cps = toCodePoints(text);
  const spans: Span[] = [];
  items.forEach((item, findingIndex) => {
    const { start, end, quote } = item;
    if (start === null || end === null) return;
    if (!Number.isInteger(start) || !Number.isInteger(end)) return;
    if (start < 0 || end > cps.length || end <= start) return;
    if (cps.slice(start, end).join('') !== quote) return;
    spans.push({ start, end, findingIndex });
  });
  return spans;
}
